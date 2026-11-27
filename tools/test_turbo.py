"""Isolated tests for infcode Turbo (src/turbo.py). Never touches the real infcode install.

    python tools\\test_turbo.py                      # offline tests only
    python tools\\test_turbo.py --url http://127.0.0.1:8799   # also against a local `npm run dev` / `wrangler dev`

Everything runs with LOCALAPPDATA pointed at a fresh temporary folder.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="", help="local Worker to test against (wrangler dev)")
args = ap.parse_args()

TMP = Path(tempfile.mkdtemp(prefix="infcode-turbo-test-"))
os.environ["LOCALAPPDATA"] = str(TMP)
os.environ["XDG_DATA_HOME"] = str(TMP)
if args.url:
    os.environ["INFCODE_TURBO_URL"] = args.url
    os.environ["INFCODE_TURBO_ROUTE"] = "direct"   # local Worker: no exit to go through
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
os.environ["INFCODE_TURBO"] = "1"   # 3.8 ships Turbo switched off (turbo.AVAILABLE); test the feature itself

import turbo  # noqa: E402

assert str(turbo.TURBO_FILE).startswith(str(TMP)), "must never use the real infcode folder"

passed = failed = 0


def check(name: str, cond: bool, extra: str = "") -> None:
    global passed, failed
    if cond:
        passed += 1
        print(f"  ok   {name}")
    else:
        failed += 1
        print(f"  FAIL {name} {extra}")


def set_switch(on: bool | None) -> None:
    turbo.SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {} if on is None else {"turbo": on}
    turbo.SETTINGS_FILE.write_text(json.dumps(data), encoding="utf-8")


print("offline")
# Same keys as the site (values printed by web/src/turbo.mjs turboHash for 2026-11-18).
D = "2026-11-18"
check("v6 key = site", turbo.key(D, "2a09:bac5:5c48:1c3::2d:bd") == "490437276dcd4014")
check("v6 same /64 = same key", turbo.key(D, "2A09:BAC5:5C48:01C3:ffff::1") == "490437276dcd4014")
check("v4 key = site", turbo.key(D, "185.220.101.4") == "466066b8b68ae161")
check("mapped v4 = v4", turbo.key(D, "::ffff:185.220.101.4") == "466066b8b68ae161")
check("2001:db8::1 = site", turbo.key(D, "2001:db8::1") == "f2f89167fbcc5dca")
check("not an address", turbo.key(D, "hello") == "" and turbo.canon("") == "")
from datetime import datetime, timezone  # noqa: E402
want = datetime(2026, 11, 19, 1, 5, tzinfo=timezone.utc).timestamp()
check("expiry 01:05 UTC next day", turbo.expiry(D) == want, str(turbo.expiry(D)))

set_switch(None)
check("on by default", turbo.enabled())
now = time.time()
today = turbo.utc_day(now)
yesterday = turbo.utc_day(now - 86400)
st = turbo._state()
st["entries"] = {
    turbo.key(today, "185.220.101.4"): [today, "t", int(now * 1000)],
    turbo.key(yesterday, "185.220.101.9"): [yesterday, "t", int(now * 1000)],
    turbo.key("2020-01-01", "185.220.101.7"): ["2020-01-01", "t", 0],
}
turbo._save(st)
check("listed today", turbo.is_listed("185.220.101.4"))
check("yesterday counts only until 01:05 UTC",
      turbo.is_listed("185.220.101.9") == (now < turbo.expiry(yesterday)))
check("expired entry ignored", not turbo.is_listed("185.220.101.7"))
check("unlisted", not turbo.is_listed("185.220.101.5"))
set_switch(False)
check("switch off -> nothing listed", not turbo.is_listed("185.220.101.4"))
check("switch off -> no report", turbo.report_hit("tor", "185.220.101.4", route=[]) == (False, "off"))
check("status off", turbo.status()["state"] == "off")
set_switch(True)
check("custom proxy never reported", turbo.report_hit("custom", "1.2.3.4") == (False, "mode"))
_route_env = os.environ.pop("INFCODE_TURBO_ROUTE", None)
check("no route -> not sent", turbo.route_for("custom") is None and turbo.route_for("clean") is None)
if _route_env:
    os.environ["INFCODE_TURBO_ROUTE"] = _route_env
turbo.note_skip(2)
check("skips counted", turbo.status()["skipped_today"] == 2)

# Offline: no answer -> pause, cached entries still count.
turbo.TURBO_URL = "http://127.0.0.1:9"   # nothing listens there
turbo.sync("tor", force=True, route=[])
t0 = time.time()
check("down site -> next try waits (no delay on a hop)",
      turbo.report_hit("tor", "185.220.101.4", route=[])[0] is False and time.time() - t0 < 0.5)
s = turbo.status()
check("no github.com/krystaldevrblx/infcode -> paused", s["state"] == "paused", str(s))
check("paused keeps what it knew", turbo.is_listed("185.220.101.4"))

if args.url:
    print(f"against {args.url}")
    turbo.TURBO_URL = args.url.rstrip("/")
    turbo.TURBO_FILE.unlink(missing_ok=True)
    # wrangler dev sees the request from 127.0.0.1: that's "the exit" here.
    ok, why = turbo.report_hit("tor", "127.0.0.1")
    check("report from the exit is listed", ok and why in ("listed", "already listed"), why)
    check("now listed locally", turbo.is_listed("127.0.0.1"))
    ok, why = turbo.report_hit("tor", "185.220.101.4")
    check("report for an address we aren't on -> refused", (ok, why) == (False, "not_from_exit"), why)
    check("refused one not listed", not turbo.is_listed("185.220.101.4"))
    ok2, why2 = turbo.report_hit("vpn", "127.0.0.1")
    check("same exit twice -> already listed", ok2 and why2 == "already listed", why2)
    # wrangler dev reports this PC's own network, not Cloudflare's: a "WARP" report from it must be refused.
    ok3, why3 = turbo.report_hit("warp", "127.0.0.1")
    check("WARP report not from Cloudflare -> refused", (ok3, why3) == (False, "not_from_exit"), why3)
    turbo.TURBO_FILE.unlink(missing_ok=True)
    check("fresh install syncs the list", turbo.sync("tor", force=True))
    check("synced list has it", turbo.is_listed("127.0.0.1"))
    s = turbo.status()
    check("status on", s["state"] == "on" and s["listed"] >= 1, str(s))
    raw = turbo.TURBO_FILE.read_text(encoding="utf-8")
    check("local file holds no address", "127.0.0.1" not in raw)

print(f"\n{passed} passed, {failed} failed  (temp folder {TMP})")
sys.exit(1 if failed else 0)
