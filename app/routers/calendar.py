from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Query
from hijridate import Hijri

from app.services.calendar import (
    SUPPORTED_RANGE,
    gregorian_info,
    hijri_info,
    occasions,
    to_gregorian,
    white_days,
)

router = APIRouter()


def _today(tz: str | None) -> date:
    if not tz:
        return datetime.now(timezone.utc).date()
    try:
        return datetime.now(ZoneInfo(tz)).date()
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(status_code=400, detail=f"Unknown time zone '{tz}'")


def _current_hijri_year(tz: str | None = None) -> int:
    return hijri_info(_today(tz))["year"]


@router.get("/today", summary="Today's Hijri and Gregorian date")
def today(
    tz: str | None = Query(None, description="IANA time zone (default UTC); the date changes at local midnight"),
    adjust: int = Query(0, ge=-2, le=2, description="Shift by whole days for local moon sighting"),
):
    g = _today(tz)
    return {"success": True, "data": {"gregorian": gregorian_info(g), "hijri": hijri_info(g, adjust)}}


@router.get("/to-hijri", summary="Convert a Gregorian date to Hijri (Umm al-Qura)")
def gregorian_to_hijri(
    day: date = Query(..., alias="date", description="YYYY-MM-DD"),
    adjust: int = Query(0, ge=-2, le=2),
):
    return {"success": True, "data": {"gregorian": gregorian_info(day), "hijri": hijri_info(day, adjust)}}


@router.get("/to-gregorian", summary="Convert a Hijri date to Gregorian (Umm al-Qura)")
def hijri_to_gregorian(
    year: int = Query(..., ge=1343, le=1500),
    month: int = Query(..., ge=1, le=12),
    day: int = Query(..., ge=1, le=30),
):
    g = to_gregorian(year, month, day)
    return {"success": True, "data": {"gregorian": gregorian_info(g), "hijri": hijri_info(g)}}


@router.get("/month", summary="Every day of a Hijri month with its Gregorian date")
def hijri_month(
    year: int | None = Query(None, ge=1343, le=1500, description="Hijri year (default: current)"),
    month: int | None = Query(None, ge=1, le=12, description="Hijri month (default: current)"),
):
    if year is None or month is None:
        h = hijri_info(datetime.now(timezone.utc).date())
        year, month = year or h["year"], month or h["month"]
    try:
        length = Hijri(year, month, 1).month_length()
    except (OverflowError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    start = to_gregorian(year, month, 1)
    days = []
    for i in range(length):
        g = start + timedelta(days=i)
        days.append({"hijri_day": i + 1, "gregorian": g.isoformat(), "weekday_en": g.strftime("%A")})
    first = Hijri(year, month, 1)
    return {"success": True, "data": {"year": year, "month": month, "month_name_ar": first.month_name("ar"),
                                      "month_name_en": first.month_name(), "length": length, "days": days}}


@router.get("/occasions", summary="Islamic occasions of a Hijri year (Ramadan, Eids, Arafah, Ashura...)")
def get_occasions(year: int | None = Query(None, ge=1343, le=1500, description="Hijri year (default: current)")):
    y = year or _current_hijri_year()
    return {"success": True, "data": occasions(y), "hijri_year": y,
            "note": "Umm al-Qura dates; the start of Ramadan and the Eids follow the moon sighting announced locally."}


@router.get("/white-days", summary="Ayyam al-Bid (13, 14, 15) of every month of a Hijri year")
def get_white_days(year: int | None = Query(None, ge=1343, le=1500)):
    y = year or _current_hijri_year()
    return {"success": True, "data": white_days(y), "hijri_year": y}


@router.get("/range", summary="Dates the converter supports")
def supported_range():
    return {"success": True, "data": SUPPORTED_RANGE}
