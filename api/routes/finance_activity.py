# ==============================================================================
# OmniAgent Finance & Activity API Router
# ==============================================================================
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from core.database import DB

logger = logging.getLogger("OmniAgent.API.FinanceActivity")

router = APIRouter(tags=["Finance & Activities"])

class ActivityCreate(BaseModel):
    activity_type: str = Field(..., description="food, workout, habit, etc.")
    title: str = Field(..., description="Title of the activity")
    amount: float = Field(0.0, description="Quantity, calories, minutes, or completion value")
    notes: Optional[str] = Field("", description="Additional context or details")

@router.get("/api/finance/summary")
async def get_finance_summary(period: str = Query("all", pattern="^(all|day|week|month|year)$")):
    """Retrieves aggregated finance totals for a given timeframe."""
    try:
        summary = DB.get_finance_summary(period=period)
        return {"success": True, "period": period, **summary}
    except Exception as e:
        logger.error(f"Error getting finance summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/finance/categories")
async def get_finance_categories(period: str = Query("all", pattern="^(all|day|week|month|year)$")):
    """Retrieves spending breakdown by expense category."""
    try:
        breakdown = DB.get_spending_by_category(period=period)
        return {"success": True, "period": period, "categories": breakdown}
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/finance/balance")
async def get_finance_balance():
    """Retrieves current net balance and totals."""
    try:
        balance = DB.get_balance()
        return {"success": True, **balance}
    except Exception as e:
        logger.error(f"Error getting balance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/api/activities")
async def log_activity(act: ActivityCreate):
    """Logs a personal activity (food, workout, habit)."""
    try:
        rec = DB.add_activity(
            activity_type=act.activity_type,
            title=act.title,
            amount=act.amount,
            notes=act.notes or ""
        )
        return {"success": True, "activity": rec}
    except Exception as e:
        logger.error(f"Error logging activity: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/activities")
async def get_activities(
    type: Optional[str] = Query(None, alias="type"),
    date: Optional[str] = Query(None),
    limit: int = Query(50, le=200)
):
    """Queries logged activities with optional type and date filters."""
    try:
        records = DB.get_activities(activity_type=type, date_str=date, limit=limit)
        return {"success": True, "count": len(records), "activities": records}
    except Exception as e:
        logger.error(f"Error querying activities: {e}")
        raise HTTPException(status_code=500, detail=str(e))
