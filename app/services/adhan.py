"""Prayer times, a faithful Python port of the Adhan library.

This is the algorithm the Zad Al-Muslim app runs on the device
(Tasbee7 data/adhan.js, adhan-js by Batoul Apps, MIT licence), so the API
returns the same minutes as the app. Formulas are from Jean Meeus,
"Astronomical Algorithms". tests/test_adhan_parity.py checks this port
against adhan.js itself when Node.js and a Tasbee7 checkout are available.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

UTC = timezone.utc
NAN = float("nan")


# --------------------------------------------------------------------------- math
def _rad(d: float) -> float:
    return d * math.pi / 180.0


def _deg(r: float) -> float:
    return r * 180.0 / math.pi


def _normalize(num: float, mx: float) -> float:
    return num - mx * math.floor(num / mx)


def _unwind(angle: float) -> float:
    return _normalize(angle, 360.0)


def _quadrant_shift(angle: float) -> float:
    if -180 <= angle <= 180:
        return angle
    return angle - 360 * _js_round(angle / 360)


def _js_round(x: float) -> float:
    """Math.round: halves round towards +infinity."""
    return math.floor(x + 0.5)


def _asin(x: float) -> float:
    return math.asin(x) if -1 <= x <= 1 else NAN


def _acos(x: float) -> float:
    return math.acos(x) if -1 <= x <= 1 else NAN


def is_leap_year(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def day_of_year(d: date) -> int:
    return d.timetuple().tm_yday


# ------------------------------------------------------------------ astronomical
def mean_solar_longitude(T):
    return _unwind(280.4664567 + 36000.76983 * T + 0.0003032 * T ** 2)


def mean_lunar_longitude(T):
    return _unwind(218.3165 + 481267.8813 * T)


def ascending_lunar_node_longitude(T):
    return _unwind(125.04452 - 1934.136261 * T + 0.0020708 * T ** 2 + T ** 3 / 450000)


def mean_solar_anomaly(T):
    return _unwind(357.52911 + 35999.05029 * T - 0.0001537 * T ** 2)


def solar_equation_of_the_center(T, M):
    m = _rad(M)
    return ((1.914602 - 0.004817 * T - 0.000014 * T ** 2) * math.sin(m)
            + (0.019993 - 0.000101 * T) * math.sin(2 * m)
            + 0.000289 * math.sin(3 * m))


def apparent_solar_longitude(T, L0):
    longitude = L0 + solar_equation_of_the_center(T, mean_solar_anomaly(T))
    omega = 125.04 - 1934.136 * T
    return _unwind(longitude - 0.00569 - 0.00478 * math.sin(_rad(omega)))


def mean_obliquity_of_the_ecliptic(T):
    return 23.439291 - 0.013004167 * T - 0.0000001639 * T ** 2 + 0.0000005036 * T ** 3


def apparent_obliquity_of_the_ecliptic(T, eps0):
    return eps0 + 0.00256 * math.cos(_rad(125.04 - 1934.136 * T))


def mean_sidereal_time(T):
    jd = T * 36525 + 2451545.0
    theta = (280.46061837 + 360.98564736629 * (jd - 2451545)
             + 0.000387933 * T ** 2 - T ** 3 / 38710000)
    return _unwind(theta)


def nutation_in_longitude(L0, Lp, omega):
    return (-17.2 / 3600 * math.sin(_rad(omega)) - 1.32 / 3600 * math.sin(2 * _rad(L0))
            - 0.23 / 3600 * math.sin(2 * _rad(Lp)) + 0.21 / 3600 * math.sin(2 * _rad(omega)))


def nutation_in_obliquity(L0, Lp, omega):
    return (9.2 / 3600 * math.cos(_rad(omega)) + 0.57 / 3600 * math.cos(2 * _rad(L0))
            + 0.1 / 3600 * math.cos(2 * _rad(Lp)) - 0.09 / 3600 * math.cos(2 * _rad(omega)))


def altitude_of_celestial_body(phi, delta, H):
    return _deg(_asin(math.sin(_rad(phi)) * math.sin(_rad(delta))
                      + math.cos(_rad(phi)) * math.cos(_rad(delta)) * math.cos(_rad(H))))


def approximate_transit(L, theta0, a2):
    return _normalize((a2 - L - theta0) / 360, 1)


def interpolate(y2, y1, y3, n):
    a, b = y2 - y1, y3 - y2
    return y2 + n / 2 * (a + b + n * (b - a))


def interpolate_angles(y2, y1, y3, n):
    a, b = _unwind(y2 - y1), _unwind(y3 - y2)
    return y2 + n / 2 * (a + b + n * (b - a))


def corrected_transit(m0, L, theta0, a2, a1, a3):
    lw = -L
    theta = _unwind(theta0 + 360.985647 * m0)
    a = _unwind(interpolate_angles(a2, a1, a3, m0))
    H = _quadrant_shift(theta - lw - a)
    return (m0 + H / -360) * 24


def corrected_hour_angle(m0, h0, lat, lng, after_transit, theta0, a2, a1, a3, d2, d1, d3):
    lw = -lng
    term1 = math.sin(_rad(h0)) - math.sin(_rad(lat)) * math.sin(_rad(d2))
    term2 = math.cos(_rad(lat)) * math.cos(_rad(d2))
    H0 = _deg(_acos(term1 / term2))
    if math.isnan(H0):
        return NAN
    m = m0 + H0 / 360 if after_transit else m0 - H0 / 360
    theta = _unwind(theta0 + 360.985647 * m)
    a = _unwind(interpolate_angles(a2, a1, a3, m))
    delta = interpolate(d2, d1, d3, m)
    H = theta - lw - a
    h = altitude_of_celestial_body(lat, delta, H)
    dm = (h - h0) / (360 * math.cos(_rad(delta)) * math.cos(_rad(lat)) * math.sin(_rad(H)))
    return (m + dm) * 24


def julian_day(year: int, month: int, day: float, hours: float = 0) -> float:
    Y = year if month > 2 else year - 1
    M = month if month > 2 else month + 12
    D = day + hours / 24
    A = int(Y / 100)
    B = int(2 - A + int(A / 4))
    return int(365.25 * (Y + 4716)) + int(30.6001 * (M + 1)) + D + B - 1524.5


def julian_century(jd: float) -> float:
    return (jd - 2451545.0) / 36525


def days_since_solstice(doy: int, year: int, latitude: float) -> int:
    days_in_year = 366 if is_leap_year(year) else 365
    if latitude >= 0:
        d = doy + 10
        if d >= days_in_year:
            d -= days_in_year
    else:
        d = doy - (173 if is_leap_year(year) else 172)
        if d < 0:
            d += days_in_year
    return d


def _season_adjustment(dyy, a, b, c, d):
    if dyy < 91:
        return a + (b - a) / 91.0 * dyy
    if dyy < 137:
        return b + (c - b) / 46.0 * (dyy - 91)
    if dyy < 183:
        return c + (d - c) / 46.0 * (dyy - 137)
    if dyy < 229:
        return d + (c - d) / 46.0 * (dyy - 183)
    if dyy < 275:
        return c + (b - c) / 46.0 * (dyy - 229)
    return b + (a - b) / 91.0 * (dyy - 275)


def season_adjusted_morning_twilight(latitude, doy, year, sunrise: datetime) -> datetime:
    lat = abs(latitude)
    a, b = 75 + 28.65 / 55.0 * lat, 75 + 19.44 / 55.0 * lat
    c, d = 75 + 32.74 / 55.0 * lat, 75 + 48.1 / 55.0 * lat
    adj = _season_adjustment(days_since_solstice(doy, year, latitude), a, b, c, d)
    return sunrise + timedelta(seconds=_js_round(adj * -60.0))


def season_adjusted_evening_twilight(latitude, doy, year, sunset: datetime, shafaq: str) -> datetime:
    lat = abs(latitude)
    if shafaq == "ahmer":
        a, b, c, d = 62 + 17.4 / 55.0 * lat, 62 - 7.16 / 55.0 * lat, 62 + 5.12 / 55.0 * lat, 62 + 19.44 / 55.0 * lat
    elif shafaq == "abyad":
        a, b, c, d = 75 + 25.6 / 55.0 * lat, 75 + 7.16 / 55.0 * lat, 75 + 36.84 / 55.0 * lat, 75 + 81.84 / 55.0 * lat
    else:
        a, b, c, d = 75 + 25.6 / 55.0 * lat, 75 + 2.05 / 55.0 * lat, 75 - 9.21 / 55.0 * lat, 75 + 6.14 / 55.0 * lat
    adj = _season_adjustment(days_since_solstice(doy, year, latitude), a, b, c, d)
    return sunset + timedelta(seconds=_js_round(adj * 60.0))


class SolarCoordinates:
    def __init__(self, jd: float):
        T = julian_century(jd)
        L0 = mean_solar_longitude(T)
        Lp = mean_lunar_longitude(T)
        omega = ascending_lunar_node_longitude(T)
        lam = _rad(apparent_solar_longitude(T, L0))
        theta0 = mean_sidereal_time(T)
        d_psi = nutation_in_longitude(L0, Lp, omega)
        d_eps = nutation_in_obliquity(L0, Lp, omega)
        eps0 = mean_obliquity_of_the_ecliptic(T)
        eps_app = _rad(apparent_obliquity_of_the_ecliptic(T, eps0))
        self.declination = _deg(math.asin(math.sin(eps_app) * math.sin(lam)))
        self.right_ascension = _unwind(_deg(math.atan2(math.cos(eps_app) * math.sin(lam), math.cos(lam))))
        self.apparent_sidereal_time = theta0 + d_psi * 3600 * math.cos(_rad(eps0 + d_eps)) / 3600


class SolarTime:
    def __init__(self, d: date, lat: float, lng: float):
        jd = julian_day(d.year, d.month, d.day, 0)
        self.lat, self.lng = lat, lng
        self.solar = SolarCoordinates(jd)
        self.prev = SolarCoordinates(jd - 1)
        self.next = SolarCoordinates(jd + 1)
        m0 = approximate_transit(lng, self.solar.apparent_sidereal_time, self.solar.right_ascension)
        self.approx_transit = m0
        self.transit = corrected_transit(m0, lng, self.solar.apparent_sidereal_time, self.solar.right_ascension,
                                         self.prev.right_ascension, self.next.right_ascension)
        self.sunrise = self.hour_angle(-50.0 / 60.0, False)
        self.sunset = self.hour_angle(-50.0 / 60.0, True)

    def hour_angle(self, angle: float, after_transit: bool) -> float:
        s, p, n = self.solar, self.prev, self.next
        return corrected_hour_angle(self.approx_transit, angle, self.lat, self.lng, after_transit,
                                    s.apparent_sidereal_time, s.right_ascension, p.right_ascension,
                                    n.right_ascension, s.declination, p.declination, n.declination)

    def afternoon(self, shadow_length: float) -> float:
        tangent = abs(self.lat - self.solar.declination)
        inverse = shadow_length + math.tan(_rad(tangent))
        return self.hour_angle(_deg(math.atan(1.0 / inverse)), True)

    @property
    def valid(self) -> bool:
        return not (math.isnan(self.sunrise) or math.isnan(self.sunset))


def _utc(d: date, hours: float) -> datetime | None:
    """TimeComponents(num).utcDate(...): floor to whole seconds, may roll over days."""
    if hours is None or math.isnan(hours):
        return None
    h = math.floor(hours)
    m = math.floor((hours - h) * 60)
    s = math.floor((hours - (h + m / 60)) * 3600)
    return datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(hours=h, minutes=m, seconds=s)


# ------------------------------------------------------------------ parameters
PRAYERS = ("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")


@dataclass
class CalculationParameters:
    method: str = "Other"
    fajr_angle: float = 0
    isha_angle: float = 0
    isha_interval: float = 0
    maghrib_angle: float = 0
    madhab: str = "shafi"
    high_latitude_rule: str = "middleofthenight"
    adjustments: dict = field(default_factory=lambda: dict.fromkeys(PRAYERS, 0))
    method_adjustments: dict = field(default_factory=lambda: dict.fromkeys(PRAYERS, 0))
    polar_circle_resolution: str = "Unresolved"
    rounding: str = "nearest"
    shafaq: str = "general"

    def night_portions(self) -> tuple[float, float]:
        if self.high_latitude_rule == "middleofthenight":
            return 1 / 2, 1 / 2
        if self.high_latitude_rule == "seventhofthenight":
            return 1 / 7, 1 / 7
        if self.high_latitude_rule == "twilightangle":
            return self.fajr_angle / 60, self.isha_angle / 60
        raise ValueError(f"Invalid high latitude rule: {self.high_latitude_rule}")


def _method(name, fajr, isha, interval=0, maghrib_angle=0, rounding="nearest", **adj) -> CalculationParameters:
    """`adj` are the method's own minute adjustments (fajr=, sunrise=, dhuhr=, asr=, maghrib=, isha=)."""
    p = CalculationParameters(method=name, fajr_angle=fajr, isha_angle=isha, isha_interval=interval,
                              maghrib_angle=maghrib_angle, rounding=rounding)
    p.method_adjustments.update(adj)
    return p


METHODS: dict[str, dict] = {
    "MuslimWorldLeague": {"name": "Muslim World League", "build": lambda: _method("MuslimWorldLeague", 18, 17, dhuhr=1)},
    "Egyptian": {"name": "Egyptian General Authority of Survey", "build": lambda: _method("Egyptian", 19.5, 17.5, dhuhr=1)},
    "Karachi": {"name": "University of Islamic Sciences, Karachi", "build": lambda: _method("Karachi", 18, 18, dhuhr=1)},
    "UmmAlQura": {"name": "Umm al-Qura University, Makkah", "build": lambda: _method("UmmAlQura", 18.5, 0, 90)},
    "Dubai": {"name": "Dubai (UAE)", "build": lambda: _method("Dubai", 18.2, 18.2, sunrise=-3, dhuhr=3, asr=3, maghrib=3)},
    "MoonsightingCommittee": {"name": "Moonsighting Committee Worldwide",
                              "build": lambda: _method("MoonsightingCommittee", 18, 18, dhuhr=5, maghrib=3)},
    "NorthAmerica": {"name": "Islamic Society of North America (ISNA)", "build": lambda: _method("NorthAmerica", 15, 15, dhuhr=1)},
    "Kuwait": {"name": "Kuwait", "build": lambda: _method("Kuwait", 18, 17.5)},
    "Qatar": {"name": "Qatar", "build": lambda: _method("Qatar", 18, 0, 90)},
    "Singapore": {"name": "Majlis Ugama Islam Singapura", "build": lambda: _method("Singapore", 20, 18, rounding="up", dhuhr=1)},
    "Tehran": {"name": "Institute of Geophysics, University of Tehran", "build": lambda: _method("Tehran", 17.7, 14, 0, 4.5)},
    "Turkey": {"name": "Diyanet Isleri Baskanligi (Turkey)",
               "build": lambda: _method("Turkey", 18, 17, sunrise=-7, dhuhr=5, asr=4, maghrib=7)},
    "Other": {"name": "Custom angles", "build": lambda: _method("Other", 0, 0)},
}

# Names used by the Zad Al-Muslim app settings.
METHOD_ALIASES = {"UAE": "Dubai", "Egypt": "Egyptian", "MWL": "MuslimWorldLeague", "ISNA": "NorthAmerica",
                  "Makkah": "UmmAlQura", "Custom": "Other"}


def method_params(name: str) -> CalculationParameters:
    key = METHOD_ALIASES.get(name, name)
    if key not in METHODS:
        raise KeyError(name)
    return METHODS[key]["build"]()


# --------------------------------------------------------------- polar circles
LATITUDE_VARIATION_STEP = 0.5
UNSAFE_LATITUDE = 65


def _aqrab_yaum(lat, lng, d: date, days_added=1, direction=1):
    if days_added > math.ceil(365 / 2):
        return None
    test = d + timedelta(days=direction * days_added)
    st, tom = SolarTime(test, lat, lng), SolarTime(test + timedelta(days=1), lat, lng)
    if not st.valid or not tom.valid:
        return _aqrab_yaum(lat, lng, d, days_added + (0 if direction > 0 else 1), -direction)
    return lat, st, tom


def _aqrab_balad(lat, lng, d: date, latitude):
    st, tom = SolarTime(d, latitude, lng), SolarTime(d + timedelta(days=1), latitude, lng)
    if not st.valid or not tom.valid:
        if abs(latitude) >= UNSAFE_LATITUDE:
            return _aqrab_balad(lat, lng, d, latitude - math.copysign(LATITUDE_VARIATION_STEP, latitude))
        return None
    return latitude, st, tom


def _rounded_minute(dt: datetime, rounding: str) -> datetime:
    seconds = dt.second
    offset = (60 - seconds if seconds >= 30 else -seconds)
    if rounding == "up":
        offset = 60 - seconds
    elif rounding == "none":
        offset = 0
    return (dt + timedelta(seconds=offset)).replace(microsecond=0)


@dataclass
class PrayerTimes:
    fajr: datetime | None
    sunrise: datetime | None
    dhuhr: datetime | None
    asr: datetime | None
    sunset: datetime | None
    maghrib: datetime | None
    isha: datetime | None


def compute(lat: float, lng: float, d: date, params: CalculationParameters) -> PrayerTimes:
    """Prayer times (UTC datetimes) for the calendar date `d` at (lat, lng)."""
    st = SolarTime(d, lat, lng)
    tomorrow = d + timedelta(days=1)
    tom_st = SolarTime(tomorrow, lat, lng)
    dhuhr = _utc(d, st.transit)
    sunrise = _utc(d, st.sunrise)
    sunset = _utc(d, st.sunset)
    if (sunrise is None or sunset is None or math.isnan(tom_st.sunrise)) and params.polar_circle_resolution != "Unresolved":
        resolved = None
        if params.polar_circle_resolution == "AqrabYaum":
            resolved = _aqrab_yaum(lat, lng, d)
        elif params.polar_circle_resolution == "AqrabBalad":
            resolved = _aqrab_balad(lat, lng, d, lat - math.copysign(LATITUDE_VARIATION_STEP, lat))
        if resolved:
            _, st, tom_st = resolved
            dhuhr, sunrise, sunset = _utc(d, st.transit), _utc(d, st.sunrise), _utc(d, st.sunset)

    shadow = 2 if params.madhab == "hanafi" else 1
    asr = _utc(d, st.afternoon(shadow))
    tom_sunrise = _utc(tomorrow, tom_st.sunrise)
    night = (tom_sunrise - sunset).total_seconds() if tom_sunrise and sunset else NAN

    moonsighting = params.method == "MoonsightingCommittee"
    night_known = not math.isnan(night)

    fajr = _utc(d, st.hour_angle(-params.fajr_angle, False))
    if moonsighting and lat >= 55:
        fajr = sunrise - timedelta(seconds=night / 7) if sunrise and night_known else None
    safe_fajr = None
    if moonsighting and sunrise:
        safe_fajr = season_adjusted_morning_twilight(lat, day_of_year(d), d.year, sunrise)
    elif not moonsighting and sunrise and night_known:
        safe_fajr = sunrise - timedelta(seconds=params.night_portions()[0] * night)
    if fajr is None or (safe_fajr is not None and safe_fajr > fajr):
        fajr = safe_fajr

    if params.isha_interval > 0:
        isha = sunset + timedelta(minutes=params.isha_interval) if sunset else None
    else:
        isha = _utc(d, st.hour_angle(-params.isha_angle, True))
        if moonsighting and lat >= 55:
            isha = sunset + timedelta(seconds=night / 7) if sunset and night_known else None
        safe_isha = None
        if moonsighting and sunset:
            safe_isha = season_adjusted_evening_twilight(lat, day_of_year(d), d.year, sunset, params.shafaq)
        elif not moonsighting and sunset and night_known:
            safe_isha = sunset + timedelta(seconds=params.night_portions()[1] * night)
        if isha is None or (safe_isha is not None and safe_isha < isha):
            isha = safe_isha

    maghrib = sunset
    if params.maghrib_angle:
        angle_maghrib = _utc(d, st.hour_angle(-params.maghrib_angle, True))
        if angle_maghrib and sunset and isha and sunset < angle_maghrib < isha:
            maghrib = angle_maghrib

    def final(name: str, t: datetime | None) -> datetime | None:
        if t is None:
            return None
        adj = (params.adjustments.get(name) or 0) + (params.method_adjustments.get(name) or 0)
        return _rounded_minute(t + timedelta(minutes=adj), params.rounding)

    return PrayerTimes(
        fajr=final("fajr", fajr),
        sunrise=final("sunrise", sunrise),
        dhuhr=final("dhuhr", dhuhr),
        asr=final("asr", asr),
        sunset=_rounded_minute(sunset, params.rounding) if sunset else None,
        maghrib=final("maghrib", maghrib),
        isha=final("isha", isha),
    )


def sunnah_times(lat: float, lng: float, d: date, params: CalculationParameters, today: PrayerTimes) -> dict:
    """Middle and last third of the night (maghrib to the next day's fajr)."""
    nxt = compute(lat, lng, d + timedelta(days=1), params)
    if not (today.maghrib and nxt.fajr):
        return {"middle_of_the_night": None, "last_third_of_the_night": None}
    night = (nxt.fajr - today.maghrib).total_seconds()
    return {
        "middle_of_the_night": _rounded_minute(today.maghrib + timedelta(seconds=night / 2), "nearest"),
        "last_third_of_the_night": _rounded_minute(today.maghrib + timedelta(seconds=night * 2 / 3), "nearest"),
    }


# ----------------------------------------------------------------------- qibla
MAKKAH = (21.4225241, 39.8261818)


def qibla(lat: float, lng: float) -> float:
    """Bearing to the Kaaba in degrees clockwise from true north."""
    t1 = math.sin(_rad(MAKKAH[1]) - _rad(lng))
    t2 = math.cos(_rad(lat)) * math.tan(_rad(MAKKAH[0]))
    t3 = math.sin(_rad(lat)) * math.cos(_rad(MAKKAH[1]) - _rad(lng))
    return _unwind(_deg(math.atan2(t1, t2 - t3)))


def distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = _rad(lat1), _rad(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(_rad(lng2 - lng1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


__all__ = ["CalculationParameters", "METHODS", "METHOD_ALIASES", "PrayerTimes", "compute", "distance_km",
           "method_params", "qibla", "sunnah_times"]
