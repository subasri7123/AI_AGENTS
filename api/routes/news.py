from datetime import datetime, timezone
# ==============================================================================
# OmniAgent Global News Intelligence API Routes
# ==============================================================================
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from core.integrations.news_service import news_service

logger = logging.getLogger("OmniAgent.API.News")

router = APIRouter(prefix="/api/news", tags=["News Intelligence"])

@router.get("")
async def get_latest_news(
    category: Optional[str] = Query(None),
    importance: Optional[str] = Query(None),
    limit: int = Query(50, le=200)
):
    """Retrieve indexed news items with freshness telemetry and optional filters."""
    try:
        cat = category if isinstance(category, str) else None
        imp = importance if isinstance(importance, str) else None
        lim = limit if isinstance(limit, int) else 50
        items = await news_service.list_news(category=cat, importance=imp, limit=lim)
        
        last_updated_at = None
        is_stale = True
        if items:
            # Most recent created_at timestamp
            timestamps = [it.get("created_at") for it in items if it.get("created_at")]
            if timestamps:
                last_updated_at = max(timestamps)
                try:
                    dt = datetime.fromisoformat(last_updated_at.replace("Z", "+00:00"))
                    diff_seconds = (datetime.now(timezone.utc) - dt.astimezone(timezone.utc)).total_seconds()
                    # Feed is fresh if updated within last 6 hours
                    is_stale = diff_seconds > 21600
                except Exception:
                    is_stale = False
            else:
                is_stale = False
        
        return {
            "success": True, 
            "count": len(items), 
            "last_updated_at": last_updated_at,
            "is_stale": is_stale,
            "news": items
        }
    except Exception as e:
        logger.error(f"Error listing news: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/digest")
async def get_news_digest(
    category: Optional[str] = Query(None),
    limit: int = Query(10, le=50)
):
    """Retrieve executive intelligence digest grouped by category."""
    try:
        digest = await news_service.generate_digest(category=category, limit=limit)
        return {"success": True, **digest}
    except Exception as e:
        logger.error(f"Error generating digest: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/critical")
async def get_critical_alerts():
    """Retrieve critical security and infrastructure alerts."""
    try:
        critical_items = await news_service.list_news(importance="critical", limit=20)
        return {"success": True, "count": len(critical_items), "critical_alerts": critical_items}
    except Exception as e:
        logger.error(f"Error fetching critical alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/sync")
async def sync_news_feeds(limit: int = Query(25, le=50)):
    """Trigger an on-demand RSS feed synchronization."""
    try:
        new_items = await news_service.fetch_latest(limit=limit)
        return {"success": True, "synced_count": len(new_items), "new_items": new_items}
    except Exception as e:
        logger.error(f"Error syncing news: {e}")
        raise HTTPException(status_code=500, detail=str(e))
