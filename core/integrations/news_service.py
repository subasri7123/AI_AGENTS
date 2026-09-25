# ==============================================================================
# OmniAgent Global News Intelligence Service
# Automated RSS/Atom monitoring, intelligent classification, and alert triggers
# ==============================================================================
import re
import html
import httpx
import logging
import asyncio
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy import select, desc, update as sql_update
from core.db.engine import AsyncSessionLocal
from core.db.schema import NewsItem
from core.database import DB
from core.llm_adapter import LLMAdapter

logger = logging.getLogger("OmniAgent.News")

DEFAULT_FEEDS = [
    # Technology & AI
    {"url": "https://feeds.arstechnica.com/arstechnica/index", "source": "Ars Technica", "category": "technology"},
    {"url": "https://www.technologyreview.com/feed/", "source": "MIT Tech Review", "category": "AI"},
    {"url": "https://venturebeat.com/feed/", "source": "VentureBeat", "category": "AI"},
    # Electronics & Engineering
    {"url": "https://hackaday.com/feed/", "source": "Hackaday", "category": "electronics"},
    {"url": "https://www.edn.com/feed/", "source": "EDN Network", "category": "electronics"},
    {"url": "https://www.electronicsweekly.com/feeds/", "source": "Electronics Weekly", "category": "electronics"},
    # Cybersecurity
    {"url": "https://krebsonsecurity.com/feed/", "source": "Krebs on Security", "category": "cybersecurity"},
    {"url": "https://www.schneier.com/blog/atom.xml", "source": "Schneier on Security", "category": "cybersecurity"},
    {"url": "https://feeds.feedburner.com/TheHackersNews", "source": "The Hacker News", "category": "cybersecurity"},
    # Science
    {"url": "https://www.sciencedaily.com/rss/top/science.xml", "source": "Science Daily", "category": "science"},
    {"url": "https://www.nature.com/nature.rss", "source": "Nature", "category": "science"},
]

CRITICAL_KEYWORDS = [
    "zero-day", "0-day", "rce", "remote code execution", "active exploit",
    "critical vulnerability", "cve-", "supply chain attack", "grid failure",
    "infrastructure compromised", "catastrophic failure", "emergency patch"
]

IMPORTANT_KEYWORDS = [
    "semiconductor", "microcontroller", "esp32", "stm32", "risc-v", "pcb",
    "firmware", "fpga", "foundry", "tsmc", "arm", "breakthrough",
    "kernel", "compiler", "robotics", "satellite", "quantum", "datasheet"
]

def clean_html_text(raw_html: str) -> str:
    """Strips HTML tags and unescapes HTML entities."""
    if not raw_html:
        return ""
    clean = re.sub(r"<[^>]+>", " ", raw_html)
    clean = html.unescape(clean)
    return re.sub(r"\s+", " ", clean).strip()

class NewsService:
    """
    Ingests RSS/Atom feeds, prevents duplicates, categorizes importance,
    and surfaces critical infrastructure / hardware / security intelligence.
    """

    def __init__(self, feeds: Optional[List[Dict[str, str]]] = None):
        self.feeds = feeds or DEFAULT_FEEDS

    def parse_feed_xml(self, xml_content: str, default_source: str = "") -> List[Dict[str, str]]:
        """Parses RSS 2.0 or Atom XML feed into structured article dicts."""
        items = []
        try:
            root = ET.fromstring(xml_content)
            # 1. Check for standard RSS 2.0 (<channel><item>)
            channel = root.find("channel")
            if channel is not None:
                source_title = channel.findtext("title") or default_source
                for item in channel.findall("item"):
                    title = clean_html_text(item.findtext("title") or "")
                    link = item.findtext("link") or ""
                    desc = clean_html_text(item.findtext("description") or "")
                    pub_date = item.findtext("pubDate") or ""
                    if title and link:
                        items.append({
                            "title": title,
                            "url": link.strip(),
                            "summary": desc[:500],
                            "source": source_title.strip(),
                            "published_at": pub_date.strip()
                        })
                return items

            # 2. Check for Atom (<feed><entry>)
            atom_ns = "{http://www.w3.org/2005/Atom}"
            entries = root.findall(f"{atom_ns}entry") or root.findall("entry")
            feed_title = root.findtext(f"{atom_ns}title") or root.findtext("title") or default_source
            for entry in entries:
                title = clean_html_text(entry.findtext(f"{atom_ns}title") or entry.findtext("title") or "")
                link_elem = entry.find(f"{atom_ns}link")
                if link_elem is None:
                    link_elem = entry.find("link")
                link = link_elem.attrib.get("href", "") if link_elem is not None else ""
                summary = clean_html_text(
                    entry.findtext(f"{atom_ns}summary") or 
                    entry.findtext(f"{atom_ns}content") or 
                    entry.findtext("summary") or ""
                )
                pub_date = entry.findtext(f"{atom_ns}published") or entry.findtext(f"{atom_ns}updated") or ""
                if title and link:
                    items.append({
                        "title": title,
                        "url": link.strip(),
                        "summary": summary[:500],
                        "source": feed_title.strip(),
                        "published_at": pub_date.strip()
                    })
        except Exception as e:
            logger.warning(f"Error parsing feed XML: {e}")

        return items

    async def classify(self, title: str, summary: str, source: str = "") -> Dict[str, str]:
        """Classifies importance (critical/important/informational) and category."""
        text = f"{title} {summary}".lower()

        def _has_kw(keywords: List[str], target: str) -> bool:
            for k in keywords:
                if len(k) <= 4:
                    if re.search(r"\b" + re.escape(k) + r"\b", target):
                        return True
                elif k in target:
                    return True
            return False

        # 1. Deterministic fast heuristic with boundary checks
        importance = "informational"
        if _has_kw(CRITICAL_KEYWORDS, text):
            importance = "critical"
        elif _has_kw(IMPORTANT_KEYWORDS, text):
            importance = "important"

        category = "technology"
        if any(k in text for k in ["pcb", "microcontroller", "esp32", "semiconductor", "chip", "fpga", "soldering", "hardware", "analog"]):
            category = "electronics"
        elif any(k in text for k in ["exploit", "cve", "malware", "vulnerability", "ransomware", "hacker", "breach"]):
            category = "cybersecurity"
        elif any(k in text for k in ["llm", "neural", "deep learning", "ai model", "gpt", "gemini", "agent"]):
            category = "AI"
        elif any(k in text for k in ["physics", "quantum", "astronomy", "biology", "space", "fusion"]):
            category = "science"

        return {"importance": importance, "category": category}

    async def fetch_latest(self, feeds: Optional[List[Dict[str, str]]] = None, limit: int = 25) -> List[Dict[str, Any]]:
        """Fetches external feeds, deduplicates against DB, classifies, and persists new articles."""
        target_feeds = feeds or self.feeds
        parsed_articles = []

        headers = {"User-Agent": "OmniAgent-Intelligence/1.0 (+https://omniagent.local)"}
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=headers) as client:
            for feed in target_feeds:
                try:
                    resp = await client.get(feed["url"])
                    if resp.status_code == 200:
                        feed_items = self.parse_feed_xml(resp.text, default_source=feed.get("source", "RSS"))
                        parsed_articles.extend(feed_items)
                        # Record success
                        DB.upsert_feed_health(
                            feed_url=feed["url"],
                            source_name=feed.get("source"),
                            category=feed.get("category"),
                            last_successful_fetch=datetime.now(timezone.utc).isoformat(),
                            last_http_status=200,
                            last_article_count=len(feed_items),
                            failure_reason=None,
                            retry_count=0
                        )
                    else:
                        DB.upsert_feed_health(
                            feed_url=feed["url"],
                            source_name=feed.get("source"),
                            category=feed.get("category"),
                            last_attempted_fetch=datetime.now(timezone.utc).isoformat(),
                            last_http_status=resp.status_code,
                            failure_reason=f"HTTP {resp.status_code}",
                            retry_count='INCREMENT'
                        )
                except Exception as e:
                    logger.debug(f"Feed fetch failed for {feed.get('url')}: {e}")
                    DB.upsert_feed_health(
                        feed_url=feed["url"],
                        source_name=feed.get("source"),
                        category=feed.get("category"),
                        last_attempted_fetch=datetime.now(timezone.utc).isoformat(),
                        failure_reason=str(e),
                        retry_count='INCREMENT'
                    )

        newly_saved = []
        async with AsyncSessionLocal() as session:
            for art in parsed_articles[:limit]:
                # Check deduplication by URL or Title
                stmt = select(NewsItem).where((NewsItem.url == art["url"]) | (NewsItem.title == art["title"]))
                existing = (await session.execute(stmt)).scalar_one_or_none()
                if existing:
                    continue

                cls_info = await self.classify(art["title"], art["summary"], art["source"])
                item = NewsItem(
                    title=art["title"],
                    source=art["source"],
                    url=art["url"],
                    category=cls_info["category"],
                    summary=art["summary"],
                    importance=cls_info["importance"],
                    verification_state="verified" if "reuters" in art["source"].lower() or "ars" in art["source"].lower() else "unverified",
                    published_at=art.get("published_at", "")
                )
                session.add(item)
                await session.commit()
                await session.refresh(item)
                newly_saved.append({
                    "id": item.id,
                    "title": item.title,
                    "source": item.source,
                    "url": item.url,
                    "category": item.category,
                    "importance": item.importance,
                    "summary": item.summary,
                    "published_at": item.published_at
                })

        logger.info(f"News sync complete. Ingested {len(newly_saved)} new intelligence items.")
        return newly_saved

    async def list_news(
        self,
        category: Optional[str] = None,
        importance: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List indexed news items from PostgreSQL."""
        async with AsyncSessionLocal() as session:
            stmt = select(NewsItem).order_by(desc(NewsItem.id))
            if category and isinstance(category, str):
                stmt = stmt.where(NewsItem.category.ilike(f"%{category}%"))
            if importance and isinstance(importance, str):
                stmt = stmt.where(NewsItem.importance == importance.lower())
            stmt = stmt.limit(limit)
            records = (await session.execute(stmt)).scalars().all()
            return [
                {
                    "id": r.id,
                    "title": r.title,
                    "source": r.source,
                    "url": r.url,
                    "category": r.category,
                    "importance": r.importance,
                    "summary": r.summary,
                    "published_at": r.published_at,
                    "notified": r.notified,
                    "created_at": r.created_at
                }
                for r in records
            ]

    async def check_critical_alerts(self) -> List[Dict[str, Any]]:
        """Finds unnotified critical news items and marks them notified."""
        async with AsyncSessionLocal() as session:
            stmt = select(NewsItem).where(NewsItem.importance == "critical", NewsItem.notified == False)
            alerts = (await session.execute(stmt)).scalars().all()
            if not alerts:
                return []

            res = []
            for a in alerts:
                a.notified = True
                res.append({
                    "id": a.id,
                    "title": a.title,
                    "source": a.source,
                    "url": a.url,
                    "category": a.category,
                    "summary": a.summary
                })
            await session.commit()
            return res

    async def generate_digest(self, category: Optional[str] = None, limit: int = 10) -> Dict[str, Any]:
        """Generates an executive intelligence digest grouped by category."""
        items = await self.list_news(category=category, limit=limit)
        by_category = {}
        for item in items:
            cat = item.get("category", "General")
            if cat not in by_category:
                by_category[cat] = []
            by_category[cat].append({
                "title": item["title"],
                "source": item["source"],
                "importance": item["importance"],
                "summary": item["summary"][:160] + "..." if len(item["summary"]) > 160 else item["summary"],
                "url": item["url"]
            })

        critical_count = sum(1 for it in items if it["importance"] == "critical")
        return {
            "success": True,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_items": len(items),
            "critical_count": critical_count,
            "digest": by_category
        }

news_service = NewsService()
