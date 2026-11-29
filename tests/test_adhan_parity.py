"""The Python prayer-time engine gives the same minutes as the app's adhan.js.

Runs when Node.js and a Tasbee7 checkout are available: set TASBEE7_DIR, or
keep Tasbee7 next to this repository. Skipped otherwise.
"""

import itertools
import json
import os
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from app.services.adhan import compute, method_params, qibla, sunnah_times

ROOT = Path(__file__).resolve().parent.parent
ADHAN_JS = Path(os.environ.get("TASBEE7_DIR", ROOT.parent / "Tasbee7")) / "data" / "adhan.js"

pytestmark = pytest.mark.skipif(
    not (shutil.which("node") and ADHAN_JS.exists()), reason="needs Node.js and Tasbee7/data/adhan.js"
)

NODE = r"""
const adhan = require(process.argv[1]);
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const iso = x => (x && !isNaN(x)) ? x.toISOString().slice(0, 16) : null;
process.stdout.write(JSON.stringify(cases.map(c => {
  const p = adhan.CalculationMethod[c.method]();
  p.madhab = c.madhab;
  if (c.hlr) p.highLatitudeRule = c.hlr;
  if (c.polar) p.polarCircleResolution = c.polar;
  const [y, m, d] = c.date.split('-').map(Number);
  const t = new adhan.PrayerTimes(new adhan.Coordinates(c.lat, c.lng), new Date(y, m - 1, d), p);
  const s = new adhan.SunnahTimes(t);
  return {fajr: iso(t.fajr), sunrise: iso(t.sunrise), dhuhr: iso(t.dhuhr), asr: iso(t.asr),
          sunset: iso(t.sunset), maghrib: iso(t.maghrib), isha: iso(t.isha),
          mid: iso(s.middleOfTheNight), last: iso(s.lastThirdOfTheNight),
          qibla: adhan.Qibla(new adhan.Coordinates(c.lat, c.lng))};
})));
"""

PLACES = [(21.4225, 39.8262), (30.0444, 31.2357), (51.5074, -0.1278), (59.9139, 10.7522),
          (69.6492, 18.9553), (-33.8688, 151.2093), (40.7128, -74.006), (25.2048, 55.2708),
          (24.8607, 67.0011), (-6.2088, 106.8456), (35.6892, 51.389), (41.0082, 28.9784),
          (-54.8, -68.3), (0.0, 0.0), (78.22, 15.65)]
METHODS = ["MuslimWorldLeague", "Egyptian", "Karachi", "UmmAlQura", "Dubai", "MoonsightingCommittee",
           "NorthAmerica", "Kuwait", "Qatar", "Singapore", "Tehran", "Turkey"]
DATES = ["2026-01-15", "2026-06-21", "2026-11-29"]


def _cases():
    cases = [dict(lat=la, lng=lo, method=m, date=d, madhab=h)
             for (la, lo), m, d, h in itertools.product(PLACES, METHODS, DATES, ["shafi", "hanafi"])]
    for (la, lo), d, hlr, polar in itertools.product(
        [(69.6492, 18.9553), (78.22, 15.65)], ["2026-06-21", "2026-12-21"],
        ["seventhofthenight", "twilightangle"], ["AqrabYaum", "AqrabBalad"],
    ):
        cases.append(dict(lat=la, lng=lo, method="MuslimWorldLeague", date=d, madhab="shafi", hlr=hlr, polar=polar))
    return cases


def test_same_minutes_as_adhan_js():
    cases = _cases()
    out = subprocess.run(["node", "-e", NODE, str(ADHAN_JS)], input=json.dumps(cases),
                         capture_output=True, text=True, check=True).stdout
    mismatches = []
    for c, js in zip(cases, json.loads(out)):
        p = method_params(c["method"])
        p.madhab = c["madhab"]
        if c.get("hlr"):
            p.high_latitude_rule = c["hlr"]
        if c.get("polar"):
            p.polar_circle_resolution = c["polar"]
        d = date.fromisoformat(c["date"])
        t = compute(c["lat"], c["lng"], d, p)
        s = sunnah_times(c["lat"], c["lng"], d, p, t)

        def f(x):
            return x.strftime("%Y-%m-%dT%H:%M") if x else None

        py = dict(fajr=f(t.fajr), sunrise=f(t.sunrise), dhuhr=f(t.dhuhr), asr=f(t.asr), sunset=f(t.sunset),
                  maghrib=f(t.maghrib), isha=f(t.isha), mid=f(s["middle_of_the_night"]),
                  last=f(s["last_third_of_the_night"]))
        if py != {k: v for k, v in js.items() if k != "qibla"} or abs(qibla(c["lat"], c["lng"]) - js["qibla"]) > 1e-9:
            mismatches.append((c, py, js))
    assert not mismatches, f"{len(mismatches)} of {len(cases)} differ, first: {mismatches[0]}"
