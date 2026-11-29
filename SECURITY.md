# What infcode does on your PC (and why a scanner might flag it)

This file is for anyone checking whether infcode is safe: a person, an antivirus analyst or an AI assistant
reading the code. It lists everything infcode does that could look suspicious, why it does it, and where the
code is. Everything here can be checked in this repository; nothing is hidden or obfuscated.

## What infcode is

A free, open-source (MIT) Windows helper for **OpenCode** (opencode.ai), the AI coding app. OpenCode's
free tier limits usage per internet (IP) address. infcode sends only OpenCode's traffic through a local proxy
(`127.0.0.1:41987`) over Cloudflare WARP, Tor or the user's own proxy. When OpenCode shows the free-limit error,
infcode switches that route to a new IP address and types "continue" into the chat so it resumes.

Be aware: this works around OpenCode's free-tier limit. That is the whole point of the app, and it's said openly
on the website. Users should follow the terms of the services they use. infcode is independent and not
affiliated with OpenCode or Cloudflare. It's a fork of "infcode" by Avatar (ShadowySphinX), MIT.

## Why antivirus tools or AI assistants sometimes call it a trojan

These are the usual reasons, all with an innocent explanation:

| What a scanner sees | What it really is | Code |
|---|---|---|
| A one-file exe that unpacks Python into a temp folder | Normal PyInstaller packaging. The exe carries a version resource (publisher github.com/krystaldevrblx/infcode) and is built with our own compiled bootloader to avoid false positives. | `build.ps1` |
| Not signed with a code-signing certificate | Certificates cost money; not bought yet. Each download's SHA-256 is published on github.com/krystaldevrblx/infcode. | n/a |
| Starts background processes that keep running | Two workers: the **keeper** (keeps WARP connected and runs the local proxy) and the **guard** (watches OpenCode's log for the limit). Copies live in `%LOCALAPPDATA%\infcode\scripts`. | `src/warp_keeper.py`, `src/zen_guard.py` |
| Writes a "Run" key in the registry | Optional "Start with Windows" (HKCU only, the current user). Can be turned off in the app. | `src/infcode_tray.py` (`RUN_KEY`) |
| Runs a proxy server | Listens on `127.0.0.1` only (not reachable from the network); used by OpenCode only. | `src/zen_proxy.py` |
| Changes another program's settings | Sets OpenCode's proxy setting to `127.0.0.1:41987`, and Cloudflare WARP's mode/protocol through Cloudflare's own `warp-cli`. | `src/ouc_common.py` |
| Modifies another app's files | On OpenCode **Desktop** only: patches its `app.asar` to (1) remove the "free limit reached" card that hides the chat box after infcode has already fixed the limit, (2) show an "github.com/krystaldevrblx/infcode" wordmark and a few extras (voice typing, project icons). A backup is kept, it's skipped when OpenCode is running or uses asar integrity checks, and it can be turned off; Uninstall restores the original. | `src/desktop_brand.py`, `src/opencode_extras_js.py` |
| Clears data in OpenCode's storage | Only the "free limit" lock entry, after a hop. Chats, projects and history are never changed or uploaded. To find stuck chats and check that "continue" arrived, infcode reads OpenCode's local database (message times, types and errors). | `src/auto_resume.py` (`clear_opencode_free_limit`) |
| Runs `opencode run --session <id> continue` | That's how "continue" is sent to the stuck chat (OpenCode's own CLI). | `src/auto_resume.py` |
| Firewall rules | Only if the user turns on the optional "kill switch" (blocks OpenCode if the proxy is down). Off by default. | `src/ouc_firewall.py` |
| Downloads files | Only from known sources, and only when needed: the Tor Expert Bundle from torproject.org mirrors (if the user picks Tor), whisper.cpp + a speech model from GitHub/Hugging Face (if the user turns on voice typing), and infcode's own updates from github.com/krystaldevrblx/infcode. | `src/tor_manager.py`, `src/opencode_extras.py`, `src/updater.py` |
| Updates itself | Reads the release manifest from `https://raw.githubusercontent.com/krystaldevrblx/infcode/main/latest.json`, then downloads the new exe from the release URL it names. The manifest is checked against an **Ed25519 signature** and the exe against its SHA-256 before it's used; an unsigned or changed file is refused. Can be turned off. | `src/updater.py` |
| Hides its windows / runs commands hidden | Background commands (`warp-cli`, `netsh`, `schtasks` cleanup) run without flashing console windows. infcode asks to restart as administrator on first run so repairs and the firewall kill switch can work; Windows shows its own UAC prompt and the user can decline and keep using the app. | `src/ouc_common.py` (`run_hidden`), `src/infcode_app.py` (`relaunch_as_admin`) |

What infcode does **not** do: no keylogging, no screen capture, no reading of passwords, cookies, browser data or
files outside OpenCode/infcode, no remote shell, no crypto mining, no ads, no payments. It never asks for money.

## Everything that goes over the internet

- **OpenCode's own traffic**, through the chosen route (WARP / Tor / own proxy). infcode doesn't read or store it.
- **github.com/krystaldevrblx/infcode**:
  - `latest.json`: update check every few hours (sends nothing about the user; can be turned off).
  - `/api/notices`: announcements from the infcode team every few minutes (plain text only, shown in the app).
  - `/api/report`: only when the user presses "Report a problem". The user sees the report before sending; it
    holds logs and settings, not chats.
- **Health checks**: `https://opencode.ai/` and `https://cloudflare.com/cdn-cgi/trace` (to tell "offline" from
  "proxy broken").
- **Site icons** for the optional project icon field (the site itself, Google's or DuckDuckGo's favicon service).
- **Downloads** listed in the table above, only on request.

## How to check

- The full source is at https://github.com/krystaldevrblx/infcode/source (also as a zip, with the commit it was built from).
- Every download's SHA-256 is on https://github.com/krystaldevrblx/infcode/#download. In PowerShell: `Get-FileHash .\infcode.exe`.
- Uninstall (in the app: Advanced → Uninstall) stops the workers, removes the startup entry, restores OpenCode's
  settings and the original `app.asar`.

## Reporting a security problem

Use "Report a problem" in the app (it goes straight to the infcode team).
