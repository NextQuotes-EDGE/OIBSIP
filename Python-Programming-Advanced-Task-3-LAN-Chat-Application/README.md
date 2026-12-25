# Real-Time Multi-User Chat Application

![Chat client screenshot](docs/screenshots/chat_client.png)

## Overview
A client-server desktop chat application built with Python sockets, threads, Tkinter, and SQLite. It supports registration/login, room-based messaging, message history, and basic in-app notifications.

## Objectives
- Provide a working multi-client chat server and desktop client.
- Authenticate users before chat access.
- Persist messages locally in SQLite and reload room history.

## Technology stack
- Python 3.10+
- `socket`, `threading`, `json`, `sqlite3`
- `hashlib`/`hmac` for PBKDF2-HMAC-SHA256 password hashing
- Tkinter / ttk for the client UI
- `unittest` for tests

## Features
- TCP server with configurable host/port.
- Multiple simultaneous clients (thread per client).
- User registration and login with unique usernames.
- Passwords hashed with PBKDF2-HMAC-SHA256 + random per-user salt; constant-time verification.
- Room join/switch (`lobby` default), room-scoped message broadcast.
- Persistent message history (SQLite) loaded on room join.
- Timestamps and usernames on messages.
- In-app new-message notification (status + bell + transient toast) when window is not focused.
- Emoji shortcode support: `:smile: :heart: :thumbsup: :laugh: :sad: :fire:`
- Input validation, message length limits, max-clients limit, basic per-client rate limiting.
- Safe JSON parsing and graceful disconnection handling.

## Installation
No third-party dependencies required.

```bash
python --version  # 3.10+
```

On Linux, install Tkinter for the client if needed:

```bash
sudo apt-get install python3-tk
```

## How to run
Start server first (from `chat_application` directory):

```bash
python -m server.main --host 127.0.0.1 --port 5050
```

Start one or more clients:

```bash
python -m client.main
```

## How to use
1. Start the server.
2. In the client, enter host/port/username/password.
3. Click **Connect**, then **Register** (first time) or **Login**.
4. Type a room name and click **Join Room** to switch rooms.
5. Type a message and press Enter or click **Send**.
6. Use emoji shortcodes like `:smile:` in messages.

## Architecture
```text
client/app.py (Tkinter)  <--- newline JSON over TCP --->  server/server.py
                                                                  |-- server/auth.py
                                                                  |-- server/repository.py (SQLite)
shared/protocol.py (validation, encoding, emoji map) used by both sides
```

Server responsibilities: accept connections, authenticate, manage rooms, validate/rate-limit messages, persist and broadcast messages.
Client responsibilities: connect/auth UI, send commands, render messages, show notifications.

## Security considerations
- Passwords are never stored in plaintext; PBKDF2-HMAC-SHA256 with random salt is used.
- Password verification uses constant-time comparison (`hmac.compare_digest`).
- SQL uses parameterized queries.
- Inputs are validated (username/password/room/message size/format).
- Basic protections: max message size, connection cap, per-client rate limiting, malformed JSON handling, timeouts.
- Passwords are not logged.

## Important limitations (documented)
- **No transport encryption.** TCP traffic is plaintext. This is suitable only for a trusted local network.
- **No end-to-end encryption and not production-grade security.** Do not claim otherwise.
- **TLS is required before deployment over untrusted networks**, along with stronger session management, authentication hardening, auditing, and operational controls.
- Messages are stored in local SQLite on the server; protect the server host.
- In-app notifications are portable; native OS notifications are not implemented.

## Testing
Run from the `chat_application` directory:

```bash
python -m unittest discover -s tests -v
```
