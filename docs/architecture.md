# Architecture

## Overview
The deliverable contains three independent desktop applications, each in its
own named task folder with a README and screenshot. Application logic is
independent; the Tkinter palette and component styles are centralized in
`shared_ui/theme.py`.

## 1. Password Generator
**Goal:** generate secure passwords locally with a Tkinter UI.

- `core/generator.py` — pure logic: option validation, secure generation (`secrets`), strength heuristic.
- `ui/app.py` — Tkinter/ttk UI, clipboard handling, session-only history.
- `main.py` — launches UI.
- `shared_ui/theme.py` — shared typography, component states, and emerald palette.

Data flow: user selects options -> UI builds `PasswordOptions` -> core validates -> core generates password with `secrets` -> UI displays/copies -> history stored only in memory (max 5) -> cleared on close.

## 2. BMI Tracker
**Goal:** calculate BMI, classify, persist per-user records locally, plot trend.

- `core/bmi.py` — validation, BMI calculation/classification.
- `database/repository.py` — SQLite schema/init/CRUD (parameterized SQL).
- `charts/plot.py` — Matplotlib trend chart (lazy import).
- `ui/app.py` — Tkinter dashboard (form, result, table, chart action).
- `main.py` — launches UI.
- `shared_ui/theme.py` — shared typography, component states, and healthcare palette.

Data flow: user enters name/weight/height -> core validates/calculates -> repository inserts record (transaction via sqlite context manager) -> UI refreshes history table -> chart reads selected user's records.

## 3. Chat Application
**Goal:** multi-client authenticated room chat over TCP with local persistence.

- `shared/protocol.py` — newline-delimited JSON encoding/decoding, validation, emoji map.
- `server/auth.py` — PBKDF2-HMAC-SHA256 hashing + constant-time verification.
- `server/repository.py` — SQLite users/messages persistence.
- `server/server.py` — TCP accept loop, per-client thread, auth/room/message handling, broadcast, rate/size limits.
- `server/main.py` — CLI entry point.
- `client/app.py` — Tkinter client, background reader thread, UI event queue.
- `client/main.py` — client entry point.
- `shared_ui/theme.py` — shared typography, component states, and indigo palette.

Data flow: client connects TCP -> register/login JSON command -> server validates + auth -> server assigns session/room -> messages validated/rate-limited -> persisted to SQLite -> broadcast to same-room authenticated clients -> clients render and notify.

## Key trade-offs
- **Threads over async:** chosen for clarity and small scope; server uses locks for shared client map.
- **Plain TCP protocol:** simple/inspectable for internship; not encrypted (documented). TLS would be required for untrusted networks.
- **SQLite:** lightweight local persistence, sufficient for desktop/LAN demo.
- **No third-party deps:** reduces setup and supply-chain surface; matplotlib only where visualization is required.
