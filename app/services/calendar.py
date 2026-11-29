"""Hijri calendar: Umm al-Qura conversion (hijridate) and the main Islamic occasions."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import HTTPException
from hijridate import Gregorian, Hijri

SUPPORTED_RANGE = {"gregorian": ["1924-08-01", "2077-11-16"], "hijri": ["1343-01-01", "1500-12-30"]}

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")

# (month, day, id, Arabic, English, note)
OCCASIONS = [
    (1, 1, "islamic_new_year", "رأس السنة الهجرية", "Islamic New Year", None),
    (1, 9, "tasua", "يوم تاسوعاء", "Day of Tasu'a", "Recommended to fast with Ashura"),
    (1, 10, "ashura", "يوم عاشوراء", "Day of Ashura", "Fasting expiates the previous year (Muslim)"),
    (9, 1, "ramadan_start", "بداية شهر رمضان", "First day of Ramadan", None),
    (9, 21, "last_ten_nights", "العشر الأواخر من رمضان", "Last ten nights of Ramadan",
     "The first of the ten nights begins at maghrib of the 20th"),
    (10, 1, "eid_al_fitr", "عيد الفطر", "Eid al-Fitr", None),
    (12, 1, "dhul_hijjah_ten_days", "العشر الأوائل من ذي الحجة", "First ten days of Dhul-Hijjah", None),
    (12, 8, "tarwiyah", "يوم التروية", "Day of Tarwiyah", None),
    (12, 9, "arafah", "يوم عرفة", "Day of Arafah", "Fasting expiates two years (Muslim), for those not at Hajj"),
    (12, 10, "eid_al_adha", "عيد الأضحى", "Eid al-Adha", None),
    (12, 11, "tashreeq_1", "أول أيام التشريق", "First day of Tashreeq", None),
    (12, 12, "tashreeq_2", "ثاني أيام التشريق", "Second day of Tashreeq", None),
    (12, 13, "tashreeq_3", "ثالث أيام التشريق", "Third day of Tashreeq", None),
]


def _range_error(e: Exception):
    raise HTTPException(status_code=400, detail=f"Date outside the Umm al-Qura table ({e})")


def hijri_info(g: date, adjust: int = 0) -> dict:
    """Hijri date of a Gregorian date; `adjust` shifts by whole days for local moon sighting."""
    try:
        h = Gregorian.fromdate(g + timedelta(days=adjust)).to_hijri()
    except (OverflowError, ValueError) as e:
        _range_error(e)
    day_ar = str(h.day).translate(ARABIC_DIGITS)
    year_ar = str(h.year).translate(ARABIC_DIGITS)
    return {
        "date": h.isoformat(),
        "year": h.year,
        "month": h.month,
        "day": h.day,
        "month_name_en": h.month_name(),
        "month_name_ar": h.month_name("ar"),
        "weekday_en": h.day_name(),
        "weekday_ar": h.day_name("ar"),
        "month_length": h.month_length(),
        "formatted_ar": f"{h.day_name('ar')} {day_ar} {h.month_name('ar')} {year_ar} هـ",
        "formatted_en": f"{h.day_name()}, {h.day} {h.month_name()} {h.year} AH",
        "adjustment": adjust,
        "calendar": "umm-al-qura",
    }


def to_gregorian(year: int, month: int, day: int) -> date:
    try:
        return Hijri(year, month, day).to_gregorian()
    except (OverflowError, ValueError) as e:
        _range_error(e)


def gregorian_info(g: date) -> dict:
    return {"date": g.isoformat(), "year": g.year, "month": g.month, "day": g.day,
            "weekday_en": g.strftime("%A"), "month_name_en": g.strftime("%B")}


def occasions(hijri_year: int) -> list[dict]:
    out = []
    for m, d, oid, ar, en, note in OCCASIONS:
        g = to_gregorian(hijri_year, m, d)
        out.append({"id": oid, "name_ar": ar, "name_en": en, "hijri": f"{hijri_year:04d}-{m:02d}-{d:02d}",
                    "gregorian": g.isoformat(), "weekday_en": g.strftime("%A"), **({"note": note} if note else {})})
    return out


def white_days(hijri_year: int) -> list[dict]:
    """Ayyam al-Bid (13th, 14th, 15th) of each month: recommended fasting days."""
    out = []
    for m in range(1, 13):
        days = [to_gregorian(hijri_year, m, d).isoformat() for d in (13, 14, 15)]
        out.append({"hijri_month": m, "month_name_ar": Hijri(hijri_year, m, 1).month_name("ar"),
                    "month_name_en": Hijri(hijri_year, m, 1).month_name(), "gregorian": days})
    return out
