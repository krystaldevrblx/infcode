<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/infcode-wordmark-dark.svg">
    <img src="assets/brand/infcode-wordmark.svg" alt="infcode" width="360">
  </picture>
</p>

<p align="center">
  <b>keep opencode working when the free limit hits.</b><br>
  infcode gives opencode a fresh internet address the moment the limit appears and tells the chat to continue, so you keep working.
</p>

<p align="center">
  <a href="https://github.com/krystaldevrblx/infcode/releases/latest"><img alt="download" src="https://img.shields.io/badge/download-windows-1447d6?style=for-the-badge&labelColor=04060a"></a>
  <a href="https://github.com/krystaldevrblx/infcode"><img alt="web: github.com/krystaldevrblx/infcode" src="https://img.shields.io/badge/web-github.com/krystaldevrblx/infcode-f5faff?style=for-the-badge&labelColor=04060a"></a>
  <a href="LICENSE"><img alt="mit license" src="https://img.shields.io/badge/license-mit-f5faff?style=for-the-badge&labelColor=04060a"></a>
</p>

![infcode](assets/ui-preview.png)

---

## what it does

[opencode](https://opencode.ai/) has a free tier with a usage limit, counted per internet address. when you reach it, opencode stops answering and shows a "free usage limit" message.

infcode runs quietly next to opencode and:

1. **watches** opencode's log for the limit message.
2. **hops** to a fresh internet address (through cloudflare's free warp app) in about ten seconds.
3. **continues** your chat: it clears the limit banner, sends "continue" for you and checks that it arrived.

your chats and history are never changed or uploaded. you just keep working.

it's free and open source (mit). it never asks for money or an account.

## download and run

1. **install opencode** and open it once so it sets itself up.
2. **install cloudflare warp** (the free "1.1.1.1" app) and open it once to accept its terms. no account needed, and you don't have to switch it on.
3. **download `infcode.exe`** from the [releases page](https://github.com/krystaldevrblx/infcode/releases/latest).
4. **run it as administrator.** right-click `infcode.exe` and pick "run as administrator". if you forget, infcode shows a banner with a button that restarts it elevated for you. windows asks once; the window closes and reopens with permission.
5. **follow the four-step tour.** it explains what infcode does, what it needs, and confirms the administrator permission. it takes about thirty seconds and only shows once.

then use opencode as usual. that's it. infcode updates itself.

why administrator? the parts that repair opencode, reset its local limit lock and touch cloudflare's settings need it. infcode still works without it, but some repairs stay locked until you say yes. you can always restart it elevated later from the banner or from the tour.

> **"windows protected your pc"?** infcode isn't signed with a paid certificate yet, so windows may warn you the first time. click **more info → run anyway**. every line of code is in this repository, and github.com/krystaldevrblx/infcode shows each download's sha-256 so you can check the file.

## how it runs discreetly

infcode is built to disappear.

- **the tray, not the taskbar.** closing the window with **x** keeps infcode running next to the clock. use **quit infcode** in the tray menu to close it completely.
- **no console windows.** the keeper and the guard run hidden. you never see a black terminal flash.
- **you don't need the window open.** the background keeper owns the local connection, so opencode keeps working even when infcode's window is closed.
- **it starts with windows.** turn that off under **advanced → infcode app** if you prefer to launch it yourself.
- **one small dot tells you everything.** green: working. amber: working, but something needs a look (or it's switching address). red: opencode can't work right now; open infcode and press **fix everything**.
- **nothing is uploaded.** chats, logs and settings stay on your pc. the only outbound traffic is the limit check, the address change, update and notice checks, and a report you explicitly send.

## what's new in 1.0

the whole interface was rebuilt: a cold light-blue and black "frost" look, a fluid layout that fills the window instead of a fixed column, a proper first-run tour, and an administrator alert that only appears when windows did not start infcode elevated.

ranking is gone. no leaderboard, no handle, no sharing. the app is about keeping opencode running, nothing else.

### limit radar

the home screen now shows what opencode's free tier actually did today: free answers, chats, new addresses, limits handled, continues sent, tokens, and a live countdown to the daily reset. there is no honest "messages left" number, because the cap belongs to each address and opencode does not publish it. the radar shows what happened, not a guess.

### restore points

opencode's chats live in one sqlite database. before a big change, press **save a restore point** under **advanced → your data**. infcode copies the database and its own settings into `%localappdata%\infcode\restore` and keeps the last five.

restoring asks you to close opencode first, saves the current state as a safety snapshot, then swaps the database back. nothing is deleted if the safety copy fails.

### chat export

**export chats** writes every conversation with text to plain markdown files in `documents\infcode-chats\<timestamp>\`, with an `index.md` that links them all. good for backups, notes, or moving a conversation somewhere else. nothing leaves your pc.

## coming from openhop

if openhop is installed, infcode notices and offers a one-click switch. it is opt-in: nothing happens until you press **switch to infcode**.

the switch stops openhop's background workers and logon tasks, takes its old shim folder out of `path`, and copies only the settings infcode does not have yet. **the openhop folder is kept exactly where it is**, so you can go back. infcode never deletes or renames it.

## everyday use

**click the tray icon** to open infcode. **right-click it** for **get a new ip** (switch address right now), **fix everything** (check every part and repair what it can) and **quit infcode**.

the window has two views:

- **simple**: is it working, launch opencode, get a new ip, protection on/off, token usage, the limit radar.
- **advanced**: connection type, logs, error history, restore points, chat export, repair tools and settings.

you get a small notification when something needs you, and when infcode switched to a new address for you.

### connection type

- **only opencode** *(recommended)*: only opencode goes through cloudflare. your browser, games and calls stay on your normal internet and are never interrupted when infcode switches address.
- **whole pc**: everything on your computer goes through cloudflare warp.
- **other routes:** tor (infcode downloads it if you pick it), your own proxy list, or "clean endpoints" for networks where cloudflare is slow or blocked. when warp's addresses run out, infcode can switch to tor by itself.

### extras in opencode desktop

infcode adds a few small things to opencode desktop (each one can be turned off under **advanced → infcode app**): voice typing in the chat box (turned into text on your pc), a website or icon for each project, and the github.com/krystaldevrblx/infcode mark on the start screen.

## something isn't working?

press **fix everything** first. it solves most problems. if it doesn't, find your message below.

<details>
<summary><b>infcode doesn't open, or opens and closes by itself</b></summary>

1. wait a minute. the first start can be slow while windows checks the file. opening it again doesn't help.
2. click the `^` arrow by the clock: infcode may already be running there.
3. check your antivirus: **windows security → virus & threat protection → protection history**. if infcode is there, allow or restore it. antivirus programs often stop apps that aren't signed yet.
4. if it says webview2 or .net is missing, it tells you what to install.
5. still nothing? paste `%localappdata%\infcode\logs` into file explorer and share `startup.log` (and `crash.log`).
</details>

<details>
<summary><b>opencode says "unable to connect" / <code>econnrefused</code></b></summary>

infcode's background service isn't running, so opencode can't connect. open infcode and press **fix everything**. it usually takes a couple of seconds.
</details>

<details>
<summary><b>the "free usage limit" banner is still there, or the chat didn't continue</b></summary>

wait about ten seconds. infcode needs a moment to switch address and send "continue". if infcode says "the 'continue' didn't reach your chat", press **send again**. you can also press **get a new ip**, or type `continue` yourself.
</details>

<details>
<summary><b>warp keeps "connecting…" or shows <code>cf_happy_eyeballs_mitm_failure</code></b></summary>

your network is blocking or slowing cloudflare. press **fix everything**. if it keeps happening, go to **advanced → connection type → clean endpoints**, press **test**, and apply the fastest one. in very restricted countries, try **tor**.
</details>

<details>
<summary><b>"port already in use"</b></summary>

an old copy of infcode is still holding it. press **fix everything**, and delete old `.exe` versions you no longer use: an old version can replace the background service with its older code.
</details>

<details>
<summary><b>still stuck?</b></summary>

press **report a problem** in infcode and describe what you see. screenshots help a lot.
</details>

## what infcode changes on your pc

everything runs on your computer. to do its job, infcode:

- switches cloudflare warp's settings (mode and protocol) when you pick a connection type;
- points opencode at infcode's local connection (`127.0.0.1:41987`) through opencode's own settings;
- runs two background helpers (one keeps the connection healthy, one watches for the limit), plus a "start with windows" entry you can turn off;
- clears opencode desktop's "free limit" lock after switching address, without touching your chats;
- patches opencode desktop's `app.asar` so the "free limit" card doesn't hide the chat box, and for the extras above (a backup is kept and restored on uninstall);
- checks github.com/krystaldevrblx/infcode for new versions every few hours (signed and verified before installing; can be turned off) and for announcements from the infcode team.

the full list, with every internet connection and the file in the code that does each thing, is in **[security.md](SECURITY.md)**.

**uninstall:** open infcode, switch to **advanced** and press **uninstall** (under setup). that stops the background helpers, removes the startup entry and puts opencode back as it was. then delete `infcode.exe`.

---

## for advanced users

<details>
<summary><b>how it works</b></summary>

opencode's free limit is counted per internet address (an ipv6 `/64` block on warp). infcode routes opencode through a small local proxy on `127.0.0.1:41987` and sends that traffic out through cloudflare warp. when the limit appears in opencode's log, it asks warp for a new address, removes opencode desktop's local free-limit lock from `drafts.sqlite` (history tables are never modified) and sends `continue` with `opencode run --session <id> continue`, then checks opencode's database that it arrived.

```
opencode desktop / cli
        │  https via 127.0.0.1:41987 (infcode proxy)
        ▼
 ┌─ only opencode (default) ─▶ warp local socks5 :40000 (masque) ─▶ cloudflare ─▶ fresh ipv6 /64
 ├─ whole pc ───────────────▶ warp system tunnel (wireguard)
 ├─ clean endpoint ─────────▶ warp pinned to an unthrottled cloudflare ip
 ├─ tor ────────────────────▶ 127.0.0.1:9050 / 9150 ─▶ new circuit per hop
 └─ custom proxies ─────────▶ your socks5/http pool, round-robin
```
</details>

<details>
<summary><b>command line (windows)</b></summary>

`infcode.exe --doctor` runs a health check in the terminal, `infcode.exe --hop` gets a new address, and `infcode.exe --tray` starts in the tray. after setup, the `opencode` command is routed through infcode automatically, and these commands work in any new terminal: `infcode` (open the app), `infcode-hop` and `infcode-doctor`.
</details>

<details>
<summary><b>run or build from source</b></summary>

get the source zip from [github.com/krystaldevrblx/infcode](https://github.com/krystaldevrblx/infcode) (downloads), then:

```powershell
pip install -r requirements.txt
python src\infcode_app.py                                   # run
powershell -ExecutionPolicy Bypass -File .\build.ps1        # build the .exe
```
</details>

---

## disclaimer

infcode is an independent, unofficial project. it isn't affiliated with or endorsed by opencode or cloudflare. it works around opencode's free-tier limit; use it at your own risk and follow the terms of the services you use.

## credits

**infcode** · [github.com/krystaldevrblx/infcode](https://github.com/krystaldevrblx/infcode) · based on the original
[opencode unlimited](https://github.com/ShadowySphinX/Opencode-Unlimited-Limit-Bypass-) by **avatar (shadowysphinx)**.

## license

[mit](LICENSE). copyright (c) 2026 avatar (shadowysphinx). modifications copyright (c) 2026 infcode (https://github.com/krystaldevrblx/infcode).
