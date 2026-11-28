"""Everyday tools that do not need the network: the limit radar, restore points and chat export.

Nothing here writes to OpenCode while it is running except the export, which opens the database
read-only. A restore refuses to run while OpenCode is open, takes a safety snapshot first, and
writes the database through a temporary file so a failed copy never leaves half a database behind.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import usage_stats
from ouc_common import DEST_DIR, VERSION, append_log, next_free_reset, opencode_db_path

RESTORE_DIR = DEST_DIR / "restore"
EXPORT_DIR = Path.home() / "Documents" / "infcode-chats"
SETTINGS_FILE = DEST_DIR / "app_settings.json"
TOOLS_LOG = DEST_DIR / "logs" / "tools.log"
MAX_POINTS = 5
_OPENCODE_NAMES = ("opencode.exe", "opencode-cli.exe", "opencode-desktop.exe", "opencode")


def _log(msg: str) -> None:
    append_log(TOOLS_LOG, msg)


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _fmt_when(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- limit radar

def limit_radar(now: float | None = None, db: Path | None = None,
                usage_file: Path | None = None) -> dict:
    """Today's free-answer count, the guard's events and the daily reset countdown.

    There is no honest "messages left" number: OpenCode counts the free limit per address and
    does not publish the cap. This reports what actually happened today instead of inventing one.
    """
    now = time.time() if now is None else now
    day = usage_stats.utc_day(now)
    messages = {"msgs": [0] * 24, "chats": 0, "max_chats_hour": 0, "tok": 0}
    try:
        messages = usage_stats.messages_of_day(day, db=db)
    except Exception as exc:
        _log(f"radar could not read the chat database: {exc}")
    guard = _read_json(usage_file or usage_stats.USAGE_FILE)
    today = (guard.get("days") or {}).get(day) or {}
    hours = today.get("h") or {}

    def total(name: str) -> int:
        try:
            return sum(int(v) for v in (hours.get(name) or []))
        except Exception:
            return 0

    reset_at = int(next_free_reset(now))
    return {
        "ok": True,
        "day": day,
        "messages": sum(int(v) for v in messages.get("msgs") or []),
        "chats": int(messages.get("chats") or 0),
        "tokens": int(messages.get("tok") or 0),
        "hours": [int(v) for v in (messages.get("msgs") or [])][:24],
        "new_ips": total("hop"),
        "working_ips": total("good"),
        "limits": total("limit"),
        "continues": total("cont"),
        "spent": total("spent"),
        "reset_at": reset_at,
        "seconds_left": max(0, reset_at - int(now)),
        "updated": int(now),
    }


# ---------------------------------------------------------------- restore points

def opencode_running() -> bool:
    """True when an OpenCode process is open (the app or the CLI). infcode itself never matches."""
    try:
        import psutil
    except Exception:
        return False
    for proc in psutil.process_iter(["name"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if name in _OPENCODE_NAMES:
                return True
        except Exception:
            continue
    return False


def _sqlite_copy(src: Path, dst: Path) -> None:
    """Consistent copy even if the source is in WAL mode."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(str(src), timeout=5.0)
    try:
        target = sqlite3.connect(str(dst), timeout=5.0)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()


def _sessions_in(db: Path) -> int:
    try:
        conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=1.0)
        try:
            return int(conn.execute("SELECT COUNT(*) FROM session_v2").fetchone()[0])
        finally:
            conn.close()
    except Exception:
        return 0


def _point_id(root: Path, prefix: str = "") -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = f"{prefix}{stamp}"
    candidate, n = base, 2
    while (root / candidate).exists():
        candidate = f"{base}-{n}"
        n += 1
    return candidate


def create_restore_point(note: str = "", db_path: Path | None = None,
                         settings_path: Path | None = None, root: Path | None = None,
                         prefix: str = "", keep: int = MAX_POINTS) -> dict:
    """Snapshot the OpenCode database and infcode settings. Returns the new list."""
    root = root or RESTORE_DIR
    db = Path(db_path) if db_path else opencode_db_path()
    settings = Path(settings_path) if settings_path else SETTINGS_FILE
    if not db.is_file():
        return {"ok": False, "code": "no-database",
                "message": "OpenCode's database was not found, so there is nothing to save yet.",
                "points": list_restore_points(root)["points"]}
    point_id = _point_id(root, prefix)
    folder = root / point_id
    try:
        folder.mkdir(parents=True, exist_ok=True)
        _sqlite_copy(db, folder / "opencode.db")
        if settings.is_file():
            shutil.copy2(settings, folder / "app_settings.json")
        meta = {
            "id": point_id,
            "at": int(time.time()),
            "when": _fmt_when(time.time()),
            "version": VERSION,
            "note": str(note or ""),
            "db_name": db.name,
            "db_bytes": (folder / "opencode.db").stat().st_size,
            "sessions": _sessions_in(folder / "opencode.db"),
        }
        (folder / "point.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        _prune(root, keep)
        _log(f"restore point {point_id} created ({meta['db_bytes']} bytes, {meta['sessions']} chats)")
        return {"ok": True, "point": meta, "points": list_restore_points(root)["points"]}
    except Exception as exc:
        _log(f"restore point failed: {exc}")
        shutil.rmtree(folder, ignore_errors=True)
        return {"ok": False, "code": "error", "message": f"Could not create the restore point: {exc}",
                "points": list_restore_points(root)["points"]}


def _prune(root: Path, keep: int) -> None:
    folders = sorted((p for p in root.iterdir() if (p / "point.json").is_file()),
                     key=lambda p: p.name, reverse=True)
    for old in folders[max(1, keep):]:
        shutil.rmtree(old, ignore_errors=True)


def list_restore_points(root: Path | None = None) -> dict:
    root = root or RESTORE_DIR
    points = []
    try:
        for folder in root.iterdir():
            meta = _read_json(folder / "point.json")
            if meta and (folder / "opencode.db").is_file():
                meta["id"] = str(meta.get("id") or folder.name)
                meta["size"] = int((folder / "opencode.db").stat().st_size)
                points.append(meta)
    except Exception:
        pass
    points.sort(key=lambda p: str(p.get("id") or ""), reverse=True)
    return {"ok": True, "points": points, "folder": str(root), "max": MAX_POINTS}


def _settings_snapshot_ok(path: Path) -> bool:
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    except Exception:
        return False


def restore_restore_point(point_id: str, db_path: Path | None = None,
                          settings_path: Path | None = None, root: Path | None = None) -> dict:
    """Put a snapshot back. Refuses while OpenCode runs; snapshots the current state first."""
    root = root or RESTORE_DIR
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", str(point_id or "")):
        return {"ok": False, "code": "bad-id", "message": "That restore point name is not valid."}
    folder = root / point_id
    if not (folder / "point.json").is_file() or not (folder / "opencode.db").is_file():
        return {"ok": False, "code": "missing", "message": "That restore point no longer exists."}
    if opencode_running():
        return {"ok": False, "code": "opencode-running",
                "message": "Close OpenCode first. A database cannot be swapped while it is open."}

    db = Path(db_path) if db_path else opencode_db_path()
    settings = Path(settings_path) if settings_path else SETTINGS_FILE
    safety = create_restore_point("before restore", db_path=db, settings_path=settings,
                                  root=root, prefix="before-restore-")
    if not safety.get("ok"):
        return {"ok": False, "code": "safety-failed",
                "message": "Could not save the current state first, so nothing was restored.",
                "points": safety.get("points") or []}

    tmp = db.with_name(db.name + ".restore-tmp")
    try:
        db.parent.mkdir(parents=True, exist_ok=True)
        _sqlite_copy(folder / "opencode.db", tmp)
        for suffix in ("-wal", "-shm", "-journal"):
            try:
                db.with_name(db.name + suffix).unlink(missing_ok=True)
            except Exception:
                pass
        os.replace(tmp, db)
        snap_settings = folder / "app_settings.json"
        if snap_settings.is_file() and _settings_snapshot_ok(snap_settings):
            shutil.copy2(snap_settings, settings)
        _log(f"restored {point_id} over {db}")
        return {"ok": True, "point": point_id, "safety": safety.get("point", {}).get("id"),
                "restart": True,
                "message": "Restored. Open OpenCode again to see that snapshot.",
                "points": list_restore_points(root)["points"]}
    except Exception as exc:
        _log(f"restore of {point_id} failed: {exc}")
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        return {"ok": False, "code": "error", "message": f"Could not restore that snapshot: {exc}",
                "points": list_restore_points(root)["points"]}


# ---------------------------------------------------------------- chat export

def _safe_name(text: str, fallback: str) -> str:
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", str(text or "")).strip(" .")
    name = re.sub(r"\s+", " ", name)[:70].strip(" .")
    return name or fallback


def _assistant_text(data: dict) -> str:
    content = data.get("content")
    if isinstance(content, list):
        parts = [str(p.get("text") or "") for p in content
                 if isinstance(p, dict) and p.get("type") == "text"]
        return "\n\n".join(part for part in parts if part.strip()).strip()
    text = data.get("text")
    return text.strip() if isinstance(text, str) else ""


def _user_text(data: dict) -> str:
    text = data.get("text")
    if isinstance(text, str) and text.strip():
        return text.strip()
    meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
    display = meta.get("displayText")
    return display.strip() if isinstance(display, str) else ""


def export_chats(dest_root: Path | None = None, db_path: Path | None = None,
                 open_folder: bool = True) -> dict:
    """Write every chat with text to Markdown under Documents\\infcode-chats\\<timestamp>\\."""
    db = Path(db_path) if db_path else opencode_db_path()
    if not db.is_file():
        return {"ok": False, "code": "no-database", "message": "OpenCode's database was not found."}
    stamp = datetime.now().strftime("%Y-%m-%d %H-%M")
    folder = (dest_root or EXPORT_DIR) / stamp
    try:
        conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    except Exception as exc:
        return {"ok": False, "code": "locked", "message": f"Could not open the chat database: {exc}"}
    written = 0
    messages = 0
    index_rows = []
    try:
        conn.execute("PRAGMA query_only = ON")
        sessions = conn.execute(
            "SELECT id, title, directory, time_updated FROM session_v2 ORDER BY time_updated DESC"
        ).fetchall()
        folder.mkdir(parents=True, exist_ok=True)
        for sid, title, directory, updated in sessions:
            rows = conn.execute(
                "SELECT type, data FROM session_message WHERE session_id = ? "
                "ORDER BY time_created, seq", (sid,)).fetchall()
            chunks = []
            for kind, raw in rows:
                try:
                    data = json.loads(raw) if isinstance(raw, str) else (raw or {})
                except Exception:
                    continue
                if kind == "user":
                    text = _user_text(data)
                    if text:
                        chunks.append(("You", text))
                elif kind == "assistant":
                    text = _assistant_text(data)
                    if text:
                        chunks.append(("OpenCode", text))
            if not chunks:
                continue
            name = _safe_name(title or "", f"chat-{str(sid)[:8]}")
            filename = f"{name} - {str(sid)[:8]}.md"
            path = folder / filename
            n = 2
            while path.exists():
                path = folder / f"{name} - {str(sid)[:8]} ({n}).md"
                n += 1
            when = _fmt_when(float(updated or 0) / 1000) if updated else ""
            lines = [f"# {title or 'Chat'}", ""]
            if directory:
                lines.append(f"`{directory}`")
            if when:
                lines.append(f"_{when}_")
            lines.append("")
            for who, text in chunks:
                lines.append(f"## {who}")
                lines.append("")
                lines.append(text)
                lines.append("")
            path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
            written += 1
            messages += len(chunks)
            index_rows.append(f"- [{title or filename}](<{filename}>) - {len(chunks)} messages")
        (folder / "index.md").write_text(
            "# infcode chat export\n\n"
            f"Exported {_fmt_when(time.time())} from {db}\n\n"
            + ("\n".join(index_rows) if index_rows else "No chats with text were found.")
            + "\n", encoding="utf-8")
    except Exception as exc:
        _log(f"chat export failed: {exc}")
        return {"ok": False, "code": "error", "message": f"Could not export the chats: {exc}"}
    finally:
        conn.close()
    if open_folder:
        try:
            os.startfile(folder)  # type: ignore[attr-defined]
        except Exception:
            pass
    _log(f"exported {written} chats ({messages} messages) to {folder}")
    return {"ok": True, "folder": str(folder), "chats": written, "messages": messages,
            "message": f"Exported {written} chats to Documents\\infcode-chats."}


def open_restore_folder(root: Path | None = None) -> dict:
    root = root or RESTORE_DIR
    root.mkdir(parents=True, exist_ok=True)
    try:
        os.startfile(root)  # type: ignore[attr-defined]
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "code": "error", "message": str(exc)}
