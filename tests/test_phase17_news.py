# ==============================================================================
# Phase 17: Global News Intelligence Test Suite
# ==============================================================================
import pytest
from fastapi.testclient import TestClient
from core.db.engine import init_pg_tables, AsyncSessionLocal
from core.db.schema import NewsItem
from core.integrations.news_service import news_service
from api.main import app

client = TestClient(app)

RSS_SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Embedded Tech Wire</title>
    <link>https://embeddedtechwire.local</link>
    <item>
      <title>Espressif Announces ESP32-P4 High-Performance RISC-V SoC</title>
      <link>https://embeddedtechwire.local/esp32-p4-release</link>
      <description>The dual-core RISC-V microcontroller features hardware security, MIPI-CSI, and edge AI acceleration.</description>
      <pubDate>Thu, 25 Sep 2026 08:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Critical Zero-Day Active Exploit in Industrial RTOS Microcontroller Kernels</title>
      <link>https://embeddedtechwire.local/critical-rtos-cve</link>
      <description>Remote code execution (RCE) vulnerability allows unauthenticated takeover of industrial edge controllers.</description>
      <pubDate>Thu, 25 Sep 2026 09:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""

ATOM_SAMPLE_XML = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Cyber Defense Intelligence</title>
  <entry>
    <title>New Firmware Encryption Standards for PCB Manufacturing</title>
    <link href="https://cyberdefense.local/firmware-encryption"/>
    <summary>Novel methods to prevent hardware intellectual property theft during fab assembly.</summary>
    <published>2026-09-25T10:00:00Z</published>
  </entry>
</feed>
"""

@pytest.mark.asyncio
async def test_rss_and_atom_feed_parsing():
    """Validates XML parsing for both RSS 2.0 and Atom formats."""
    # 1. Parse RSS
    rss_items = news_service.parse_feed_xml(RSS_SAMPLE_XML, default_source="Embedded Wire")
    assert len(rss_items) == 2
    assert "ESP32-P4" in rss_items[0]["title"]
    assert rss_items[0]["url"] == "https://embeddedtechwire.local/esp32-p4-release"
    assert "Zero-Day" in rss_items[1]["title"]

    # 2. Parse Atom
    atom_items = news_service.parse_feed_xml(ATOM_SAMPLE_XML, default_source="Cyber Defense")
    assert len(atom_items) == 1
    assert "Firmware Encryption" in atom_items[0]["title"]
    assert atom_items[0]["url"] == "https://cyberdefense.local/firmware-encryption"

@pytest.mark.asyncio
async def test_news_classification_and_importance():
    """Verifies that security threats are classified as critical and hardware as important."""
    # Critical Zero-Day
    cls1 = await news_service.classify(
        title="Critical Zero-Day RCE Vulnerability in SCADA System",
        summary="Active exploit allows remote code execution without authentication."
    )
    assert cls1["importance"] == "critical"
    assert cls1["category"] == "cybersecurity"

    # Important Hardware
    cls2 = await news_service.classify(
        title="New 4-Layer PCB Routing Guidelines for High-Speed CAN Bus",
        summary="Decoupling capacitor placement and differential impedance matching."
    )
    assert cls2["importance"] == "important"
    assert cls2["category"] == "electronics"

    # Informational
    cls3 = await news_service.classify(
        title="Open Source Software Foundation Announces Annual Meetup",
        summary="Community meetup for open source contributors in Berlin."
    )
    assert cls3["importance"] == "informational"
    assert cls3["category"] == "technology"

@pytest.mark.asyncio
async def test_deduplication_and_critical_alerts():
    """Verifies that duplicate articles are omitted and critical alerts transition properly."""
    await init_pg_tables()

    # Ingest test items directly into DB
    async with AsyncSessionLocal() as session:
        item = NewsItem(
            title="CRITICAL: Global Satellite GPS Timing Outage",
            source="SpaceSec",
            url="https://spacesec.local/gps-outage-alert",
            category="cybersecurity",
            summary="Active exploit in satellite timing systems.",
            importance="critical",
            notified=False
        )
        session.add(item)
        await session.commit()

    # 1. Critical alerts check -> returns item and marks notified=True
    alerts = await news_service.check_critical_alerts()
    assert any("GPS Timing Outage" in a["title"] for a in alerts)

    # 2. Subsequent check -> should NOT re-alert already notified items
    subsequent_alerts = await news_service.check_critical_alerts()
    assert not any("GPS Timing Outage" in a["title"] for a in subsequent_alerts)

@pytest.mark.asyncio
async def test_digest_generation():
    """Ensures intelligence digest groups by category with statistics."""
    await init_pg_tables()

    digest = await news_service.generate_digest(limit=10)
    assert digest["success"] is not False
    assert "digest" in digest
    assert "critical_count" in digest
    assert isinstance(digest["digest"], dict)

def test_api_news_endpoints():
    """Tests FastAPI news endpoints."""
    # 1. List news
    res1 = client.get("/api/news?limit=10")
    assert res1.status_code == 200
    assert "news" in res1.json()

    # 2. News digest
    res2 = client.get("/api/news/digest")
    assert res2.status_code == 200
    assert res2.json()["success"] is True

    # 3. Critical alerts
    res3 = client.get("/api/news/critical")
    assert res3.status_code == 200
    assert "critical_alerts" in res3.json()
