"""Prayer times, computed locally with the same algorithm as the Zad Al-Muslim app."""

from __future__ import annotations

import calendar as pycal
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, HTTPException, Query

from app.services import adhan
from app.services.calendar import hijri_info
from app.services.data_loader import get_store
from app.utils.arabic import normalize

router = APIRouter()

PRAYER_ORDER = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")
NEAREST_CITY_KM = 150

# Default method by country when `method=auto`.
COUNTRY_METHOD = {
    "SA": "UmmAlQura", "YE": "UmmAlQura", "AE": "Dubai", "KW": "Kuwait", "QA": "Qatar",
    "EG": "Egyptian", "SD": "Egyptian", "SS": "Egyptian", "LY": "Egyptian",
    "PK": "Karachi", "BD": "Karachi", "IN": "Karachi", "AF": "Karachi",
    "IR": "Tehran", "TR": "Turkey", "SG": "Singapore", "MY": "Singapore", "ID": "Singapore",
    "US": "NorthAmerica", "CA": "NorthAmerica",
}


def _in_south_asia(lat: float, lng: float) -> bool:
    # The app's rule: Hanafi Asr is the official practice in Pakistan, India, Bangladesh, Afghanistan.
    return 6 <= lat <= 38.5 and 61 <= lng <= 93


def _city_index() -> dict[str, str]:
    """normalised Arabic name / English name / alias -> city key."""
    store = get_store()

    def build():
        idx: dict[str, str] = {}
        for n, c in store.cities.items():
            target = c.get("alias_of") or n
            for label in (n, c.get("name_en")):
                if label:
                    idx.setdefault(normalize(label), target)
        return idx

    return store.cached("city-index", build)


def _find_city(name: str) -> tuple[str, dict] | None:
    cities = get_store().cities
    key = _city_index().get(normalize(name))
    return (key, cities[key]) if key else None


def _suggest(name: str, limit: int = 5) -> list[str]:
    q = normalize(name)
    out = []
    for label, key in _city_index().items():
        if q and (q in label or label in q) and key not in out:
            out.append(key)
        if len(out) >= limit:
            break
    return out


def _nearest_city(lat: float, lng: float) -> tuple[str, dict, float] | None:
    best = None
    for n, c in get_store().cities.items():
        d = adhan.distance_km(lat, lng, c["lat"], c["lng"])
        if best is None or d < best[2]:
            best = (n, c, d)
    return best


def _zone(tz: str) -> ZoneInfo:
    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(status_code=400, detail=f"Unknown time zone '{tz}' (use an IANA name, e.g. Africa/Cairo)")


def resolve_location(city: str | None, lat: float | None, lon: float | None, tz: str | None) -> dict:
    loc: dict = {}
    if lat is not None and lon is not None:
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise HTTPException(status_code=400, detail="lat must be -90..90 and lon -180..180")
        loc = {"lat": lat, "lng": lon, "city": city}
        near = _nearest_city(lat, lon)
        if near and near[2] <= NEAREST_CITY_KM:
            loc.update(nearest_city=near[0], country=near[1]["country"], country_code=near[1]["country_code"],
                       tz=near[1]["tz"], tz_source="nearest-city")
    elif city:
        found = _find_city(city)
        if not found:
            hint = _suggest(city)
            raise HTTPException(
                status_code=404,
                detail=f"City '{city}' not found."
                + (f" Did you mean: {', '.join(hint)}?" if hint else "")
                + " Search /v1/prayer/cities?q=... or pass lat and lon.",
            )
        name, c = found
        loc = {"city": name, "name_en": c.get("name_en"), "lat": c["lat"], "lng": c["lng"], "country": c["country"],
               "country_code": c["country_code"], "tz": c["tz"], "tz_source": "city"}
    else:
        raise HTTPException(status_code=400, detail="Provide 'city', or 'lat' and 'lon'")
    if tz:
        _zone(tz)
        loc.update(tz=tz, tz_source="parameter")
    if not loc.get("tz"):
        # Last resort: the solar offset from longitude. Pass tz= for exact local times.
        offset = round(loc["lng"] / 15)
        loc.update(tz=f"Etc/GMT{-offset:+d}" if offset else "Etc/GMT", tz_source="estimated-from-longitude")
    return loc


def build_params(loc: dict, method: str, madhab: str, high_latitude_rule: str | None, polar: str | None,
                 adjustments: str | None, fajr_angle: float | None, isha_angle: float | None,
                 isha_interval: int | None) -> tuple[adhan.CalculationParameters, str, str]:
    if method == "auto":
        method = COUNTRY_METHOD.get(loc.get("country_code"), "MuslimWorldLeague")
    try:
        params = adhan.method_params(method)
    except KeyError:
        raise HTTPException(status_code=400, detail=f"Unknown method '{method}'. See /v1/prayer/methods")
    if madhab == "auto":
        madhab = "hanafi" if _in_south_asia(loc["lat"], loc["lng"]) else "shafi"
    params.madhab = madhab
    # Adhan's recommended rule: a seventh of the night above 48 degrees, else the middle of the night.
    params.high_latitude_rule = high_latitude_rule or (
        "seventhofthenight" if abs(loc["lat"]) > 48 else "middleofthenight"
    )
    if polar:
        params.polar_circle_resolution = polar
    if fajr_angle is not None:
        params.fajr_angle = fajr_angle
    if isha_angle is not None:
        params.isha_angle, params.isha_interval = isha_angle, 0
    if isha_interval is not None:
        params.isha_interval = isha_interval
    if adjustments:
        for part in adjustments.split(","):
            try:
                k, v = part.split(":")
                k = k.strip().lower()
                if k not in PRAYER_ORDER:
                    raise ValueError
                params.adjustments[k] = int(v)
            except ValueError:
                raise HTTPException(status_code=400, detail="adjustments: use e.g. fajr:2,isha:-3")
    return params, adhan.METHOD_ALIASES.get(method, method), madhab


def _fmt(t: datetime | None, zone: ZoneInfo) -> tuple[str | None, str | None]:
    if t is None:
        return None, None
    local = t.astimezone(zone)
    return local.strftime("%H:%M"), local.isoformat()


def day_times(loc: dict, d: date, params: adhan.CalculationParameters, zone: ZoneInfo) -> dict:
    t = adhan.compute(loc["lat"], loc["lng"], d, params)
    s = adhan.sunnah_times(loc["lat"], loc["lng"], d, params, t)
    timings, iso = {}, {}
    for name in ("fajr", "sunrise", "dhuhr", "asr", "sunset", "maghrib", "isha"):
        timings[name], iso[name] = _fmt(getattr(t, name), zone)
    for name, val in s.items():
        timings[name], iso[name] = _fmt(val, zone)
    return {"timings": timings, "iso": iso, "_raw": t}


def _next_prayer(loc, d, params, zone, today_raw) -> dict | None:
    now = datetime.now(zone)
    for name in PRAYER_ORDER:
        t = getattr(today_raw, name)
        if t and t > now:
            return {"prayer": name, "time": t.astimezone(zone).isoformat(),
                    "in_minutes": int((t - now).total_seconds() // 60)}
    tomorrow = adhan.compute(loc["lat"], loc["lng"], d + timedelta(days=1), params)
    if tomorrow.fajr:
        return {"prayer": "fajr", "time": tomorrow.fajr.astimezone(zone).isoformat(),
                "in_minutes": int((tomorrow.fajr - now).total_seconds() // 60), "tomorrow": True}
    return None


def _method_info(method_id: str, params: adhan.CalculationParameters) -> dict:
    return {"id": method_id, "name": adhan.METHODS.get(method_id, {}).get("name", method_id),
            "fajr_angle": params.fajr_angle, "isha_angle": params.isha_angle,
            "isha_interval": params.isha_interval, "maghrib_angle": params.maghrib_angle,
            "high_latitude_rule": params.high_latitude_rule,
            "polar_circle_resolution": params.polar_circle_resolution,
            "adjustments": {k: v for k, v in params.adjustments.items() if v},
            "method_adjustments": {k: v for k, v in params.method_adjustments.items() if v}}


COMMON = dict(
    city=Query(None, description="City name in Arabic or English (see /v1/prayer/cities)"),
    lat=Query(None, description="Latitude"),
    lon=Query(None, description="Longitude"),
    tz=Query(None, description="IANA time zone, e.g. Europe/London (default: the city's zone)"),
    method=Query("auto", description="Calculation method id (see /v1/prayer/methods) or 'auto' for the country's usual one"),
    madhab=Query("auto", pattern="^(auto|shafi|hanafi)$", description="Asr: shafi (standard) or hanafi"),
    high_latitude_rule=Query(
        None, pattern="^(middleofthenight|seventhofthenight|twilightangle)$",
        description="Default: seventhofthenight above 48 degrees latitude, else middleofthenight",
    ),
    polar=Query(None, pattern="^(Unresolved|AqrabBalad|AqrabYaum)$", description="Polar circle resolution"),
    adjustments=Query(None, description="Minute offsets, e.g. fajr:2,isha:-3"),
    fajr_angle=Query(None, ge=0, le=30),
    isha_angle=Query(None, ge=0, le=30),
    isha_interval=Query(None, ge=0, le=180, description="Minutes after maghrib (replaces the isha angle)"),
)


@router.get("/times", summary="Prayer times for a city or coordinates (computed offline)")
def get_prayer_times(
    city: str | None = COMMON["city"],
    lat: float | None = COMMON["lat"],
    lon: float | None = COMMON["lon"],
    day: date | None = Query(None, alias="date", description="YYYY-MM-DD (default: today at the location)"),
    tz: str | None = COMMON["tz"],
    method: str = COMMON["method"],
    madhab: str = COMMON["madhab"],
    high_latitude_rule: str | None = COMMON["high_latitude_rule"],
    polar: str | None = COMMON["polar"],
    adjustments: str | None = COMMON["adjustments"],
    fajr_angle: float | None = COMMON["fajr_angle"],
    isha_angle: float | None = COMMON["isha_angle"],
    isha_interval: int | None = COMMON["isha_interval"],
    hijri_adjust: int = Query(0, ge=-2, le=2, description="Shift the Hijri date for local moon sighting"),
):
    loc = resolve_location(city, lat, lon, tz)
    zone = _zone(loc["tz"])
    params, method_id, madhab_used = build_params(loc, method, madhab, high_latitude_rule, polar, adjustments,
                                                  fajr_angle, isha_angle, isha_interval)
    today_local = datetime.now(zone).date()
    d = day or today_local
    res = day_times(loc, d, params, zone)
    raw = res.pop("_raw")
    data = {
        **res["timings"],
        "iso": res["iso"],
        "date": {"gregorian": d.isoformat(), "hijri": hijri_info(d, hijri_adjust)},
        "location": loc,
        "method": _method_info(method_id, params),
        "madhab": madhab_used,
        "qibla": round(adhan.qibla(loc["lat"], loc["lng"]), 2),
    }
    if d == today_local:
        data["next"] = _next_prayer(loc, d, params, zone, raw)
    return {"success": True, "data": data, "date": f"{d.day}-{d.month}-{d.year}",
            "city": loc.get("city") or f"{loc['lat']},{loc['lng']}"}


@router.get("/calendar", summary="Prayer times for every day of a month")
def get_prayer_calendar(
    city: str | None = COMMON["city"],
    lat: float | None = COMMON["lat"],
    lon: float | None = COMMON["lon"],
    year: int | None = Query(None, ge=1925, le=2076),
    month: int | None = Query(None, ge=1, le=12),
    tz: str | None = COMMON["tz"],
    method: str = COMMON["method"],
    madhab: str = COMMON["madhab"],
    high_latitude_rule: str | None = COMMON["high_latitude_rule"],
    polar: str | None = COMMON["polar"],
    adjustments: str | None = COMMON["adjustments"],
    fajr_angle: float | None = COMMON["fajr_angle"],
    isha_angle: float | None = COMMON["isha_angle"],
    isha_interval: int | None = COMMON["isha_interval"],
    hijri_adjust: int = Query(0, ge=-2, le=2),
):
    loc = resolve_location(city, lat, lon, tz)
    zone = _zone(loc["tz"])
    params, method_id, madhab_used = build_params(loc, method, madhab, high_latitude_rule, polar, adjustments,
                                                  fajr_angle, isha_angle, isha_interval)
    today = datetime.now(zone).date()
    y, m = year or today.year, month or today.month
    days = []
    for dn in range(1, pycal.monthrange(y, m)[1] + 1):
        d = date(y, m, dn)
        res = day_times(loc, d, params, zone)
        h = hijri_info(d, hijri_adjust)
        days.append({"date": d.isoformat(), "weekday": d.strftime("%A"),
                     "hijri": {k: h[k] for k in ("date", "day", "month", "month_name_ar", "month_name_en", "year")},
                     **res["timings"]})
    return {"success": True, "data": {"year": y, "month": m, "location": loc,
                                      "method": _method_info(method_id, params), "madhab": madhab_used,
                                      "days": days}}


@router.get("/next", summary="The next prayer from now at a location")
def get_next_prayer(
    city: str | None = COMMON["city"],
    lat: float | None = COMMON["lat"],
    lon: float | None = COMMON["lon"],
    tz: str | None = COMMON["tz"],
    method: str = COMMON["method"],
    madhab: str = COMMON["madhab"],
):
    loc = resolve_location(city, lat, lon, tz)
    zone = _zone(loc["tz"])
    params, method_id, _ = build_params(loc, method, madhab, None, None, None, None, None, None)
    d = datetime.now(zone).date()
    raw = adhan.compute(loc["lat"], loc["lng"], d, params)
    return {"success": True, "data": {"location": loc, "method": method_id,
                                      "next": _next_prayer(loc, d, params, zone, raw)}}


@router.get("/qibla", summary="Qibla direction and distance to the Kaaba")
def get_qibla(city: str | None = COMMON["city"], lat: float | None = COMMON["lat"], lon: float | None = COMMON["lon"]):
    loc = resolve_location(city, lat, lon, "UTC")
    bearing = adhan.qibla(loc["lat"], loc["lng"])
    compass = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return {"success": True, "data": {
        "location": {k: loc.get(k) for k in ("city", "lat", "lng", "country")},
        "bearing": round(bearing, 2),
        "compass": compass[int((bearing + 11.25) // 22.5) % 16],
        "distance_km": round(adhan.distance_km(loc["lat"], loc["lng"], *adhan.MAKKAH), 1),
        "kaaba": {"lat": adhan.MAKKAH[0], "lng": adhan.MAKKAH[1]},
        "note": "Degrees clockwise from true north (not magnetic north).",
    }}


@router.get("/methods", summary="Calculation methods")
def list_methods():
    data = []
    for mid, m in adhan.METHODS.items():
        p = m["build"]()
        data.append(_method_info(mid, p))
    return {"success": True, "data": data, "aliases": adhan.METHOD_ALIASES,
            "auto": {"by_country": COUNTRY_METHOD, "default": "MuslimWorldLeague",
                     "madhab": "hanafi in South Asia (Pakistan, India, Bangladesh, Afghanistan), shafi elsewhere"}}


@router.get("/cities", summary="List cities (Arabic and English names) with coordinates and time zones")
def list_cities(
    q: str | None = Query(None, description="Search city name"),
    country: str | None = Query(None, description="Country name or ISO code, e.g. EG or Egypt"),
):
    store = get_store()
    key = normalize(q) if q else None
    cc = country.lower() if country else None
    data = []
    for name, c in store.cities.items():
        if key and key not in normalize(name) and key not in normalize(c.get("name_en")):
            continue
        if cc and cc not in (c.get("country_code", "").lower(), c.get("country", "").lower()):
            continue
        data.append({"name": name, **c})
    return {"success": True, "data": data, "count": len(data)}


@router.get("/countries", summary="Countries covered by the city list")
def list_countries():
    counts: dict[tuple[str, str], int] = {}
    for c in get_store().cities.values():
        k = (c["country_code"], c["country"])
        counts[k] = counts.get(k, 0) + 1
    data = [{"code": k[0], "name": k[1], "cities": v,
             "default_method": COUNTRY_METHOD.get(k[0], "MuslimWorldLeague")} for k, v in sorted(counts.items())]
    return {"success": True, "data": data, "count": len(data)}
