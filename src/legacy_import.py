"""Opt-in switch from openhop to infcode.

Detection is read-only. The import only runs when the user presses the button, and even then it
never deletes or renames the openhop folder: it stops openhop's background workers and logon
tasks, removes its shim folder from the user PATH and copies settings infcode does not have yet.
openhop itself stays installed, so the user can go back.
"""
from __future__ import annotations

import ctypes
import json
import os
import time
from pathlib import Path

from ouc_common import DEST_DIR, LOCAL_APPDATA, append_log

LEGACY_DIR = LOCAL_APPDATA / "openhop"
LEGACY_TASKS = ("openhop-Keeper", "openhop-Guard", "OpenHop-Keeper", "OpenHop-Guard")
LEGACY_RUN_VALUES = ("openhop", "OpenHop", "opencodeunlimited")
MARKER = DEST_DIR / "imported_from_openhop.txt"
SETTINGS_FILE = DEST_DIR / "app_settings.json"
LOG = DEST_DIR / "logs" / "legacy.log"


def _log(msg: str) -> None:
    append_log(LOG, msg)


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def legacy_workers() -> list[int]:
    """PIDs of openhop's keeper/guard workers (the visible app is left alone)."""
    pids: list[int] = []
    try:
        import psutil
    except Exception:
        return pids
    root = str(LEGACY_DIR).lower()
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            name = (proc.info.get("name") or "").lower()
            cmd = " ".join(proc.info.get("cmdline") or []).lower()
            is_script = root in cmd and ("warp_keeper.py" in cmd or "zen_guard.py" in cmd)
            is_worker = name.startswith("openhop") and "--worker" in cmd
            if is_script or is_worker:
                pids.append(int(proc.info["pid"]))
        except Exception:
            continue
    return pids


def detect() -> dict:
    """What the UI needs to draw the switch banner. Never changes anything."""
    installed = LEGACY_DIR.is_dir()
    return {
        "ok": True,
        "installed": installed,
        "folder": str(LEGACY_DIR),
        "running": bool(legacy_workers()) if installed else False,
        "has_settings": (LEGACY_DIR / "app_settings.json").is_file() if installed else False,
        "imported": MARKER.is_file(),
        "can_import": installed and not MARKER.is_file(),
    }


def _task_exists(name: str) -> bool:
    try:
        from ouc_common import run_hidden
        return run_hidden(["schtasks", "/Query", "/TN", name], timeout=6.0).returncode == 0
    except Exception:
        return False


def _delete_tasks() -> int:
    from ouc_common import run_hidden
    removed = 0
    for name in LEGACY_TASKS:
        if not _task_exists(name):
            continue
        try:
            run_hidden(["schtasks", "/End", "/TN", name], timeout=8.0)
            run_hidden(["schtasks", "/Delete", "/TN", name, "/F"], timeout=8.0)
            removed += 1
        except Exception as exc:
            _log(f"could not delete task {name}: {exc}")
    return removed


def _stop_workers() -> int:
    try:
        import psutil
    except Exception:
        return 0
    stopped = 0
    for pid in legacy_workers():
        try:
            proc = psutil.Process(pid)
            proc.kill()
            stopped += 1
        except Exception:
            pass
    return stopped


def _remove_run_values() -> int:
    import winreg
    removed = 0
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                            winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
            for value in LEGACY_RUN_VALUES:
                try:
                    winreg.QueryValueEx(key, value)
                except OSError:
                    continue
                try:
                    winreg.DeleteValue(key, value)
                    removed += 1
                except OSError:
                    pass
    except Exception as exc:
        _log(f"could not read the Run key: {exc}")
    return removed


def _remove_path_entry() -> bool:
    import winreg
    target = str(LEGACY_DIR / "bin").rstrip("\\").lower()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0,
                            winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
            raw, kind = winreg.QueryValueEx(key, "Path")
            parts = [p for p in str(raw).split(";") if p]
            kept = [p for p in parts if p.rstrip("\\").lower() != target]
            if len(kept) == len(parts):
                return False
            winreg.SetValueEx(key, "Path", 0, kind, ";".join(kept))
    except Exception as exc:
        _log(f"could not edit the user PATH: {exc}")
        return False
    try:  # tell open windows that PATH changed
        ctypes.windll.user32.SendMessageTimeoutW(
            0xFFFF, 0x001A, 0, ctypes.c_wchar_p("Environment"), 0x0002, 3000, None)
    except Exception:
        pass
    return True


def _merge_settings() -> int:
    """Copy only keys infcode does not have yet. Anything the user already set wins."""
    legacy = _read_json(LEGACY_DIR / "app_settings.json")
    current = _read_json(SETTINGS_FILE)
    if not legacy:
        return 0
    from infcode_tray import DEFAULT_SETTINGS
    skip = {"onboarding_done"}  # the infcode tour is new; always show it after a switch
    copied = 0
    for key in DEFAULT_SETTINGS:
        if key in skip or key in current or key not in legacy:
            continue
        current[key] = legacy[key]
        copied += 1
    if copied:
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(current, indent=2), encoding="utf-8")
        os.replace(tmp, SETTINGS_FILE)
    return copied


def import_legacy() -> dict:
    """Run the switch. The openhop folder stays exactly where it is."""
    if not LEGACY_DIR.is_dir():
        return {"ok": False, "code": "missing",
                "message": "The openhop folder was not found, so there is nothing to switch from."}
    if MARKER.is_file():
        return {"ok": True, "already": True, "message": "You already switched from openhop."}
    stopped = 0
    try:
        stopped = _stop_workers()
    except Exception as exc:
        _log(f"could not stop the openhop workers: {exc}")
    tasks = 0
    try:
        tasks = _delete_tasks()
    except Exception as exc:
        _log(f"could not delete the openhop tasks: {exc}")
    run_values = 0
    try:
        run_values = _remove_run_values()
    except Exception as exc:
        _log(f"could not clean the Run key: {exc}")
    path_removed = False
    try:
        path_removed = _remove_path_entry()
    except Exception as exc:
        _log(f"could not clean PATH: {exc}")
    copied = 0
    try:
        copied = _merge_settings()
    except Exception as exc:
        _log(f"could not copy the settings: {exc}")
    try:
        MARKER.write_text(json.dumps({
            "from": str(LEGACY_DIR),
            "at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "stopped": stopped,
            "tasks": tasks,
            "run_values": run_values,
            "path_removed": path_removed,
            "settings_copied": copied,
            "folder_kept": True,
        }), encoding="utf-8")
    except Exception as exc:
        _log(f"could not write the import marker: {exc}")
    _log(f"switched from openhop: stopped={stopped} tasks={tasks} run={run_values} "
         f"path={path_removed} settings={copied}")
    return {
        "ok": True,
        "stopped": stopped,
        "tasks": tasks,
        "run_values": run_values,
        "path_removed": path_removed,
        "settings_copied": copied,
        "folder_kept": str(LEGACY_DIR),
        "message": "infcode is now in charge. The openhop folder was kept, so you can go back.",
    }
