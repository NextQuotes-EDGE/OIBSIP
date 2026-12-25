# Python Programming Internship — Advanced Projects

This package contains three independently runnable advanced-tier projects:
1. Secure Password Generator (Tkinter + `secrets`)
2. BMI Tracker (Tkinter + SQLite + Matplotlib)
3. LAN Chat Application (TCP sockets + threaded server + Tkinter client + SQLite)

## Requirements
- Python 3.10+
- Tkinter (usually included with Python; Linux may require `python3-tk`)
- Project 2: `matplotlib`
- Project 3: standard library only

Install optional dependency:
```bash
python -m pip install matplotlib
```

## Run
From this directory:

```bash
python password_generator/main.py
python bmi_tracker/main.py
python lan_chat/server.py
python lan_chat/client.py
```

For chat, start the server first. On the same computer, leave the client host as `127.0.0.1`.
For another device on the same trusted LAN, use the server's private LAN IP address.
Do not expose the chat server directly to the public internet.

## Security and privacy notes
- Passwords are generated with Python's `secrets` module. Password history is kept only in memory and is not written to disk.
- BMI records are stored locally in `bmi_tracker/data/bmi_records.db`. They are personal information; protect the computer account and database file.
- Chat passwords are hashed with PBKDF2-HMAC-SHA256 and random salts. Chat messages are stored in a local SQLite database on the server. The TCP chat protocol is **not encrypted**. Use only on a trusted LAN; do not send sensitive information. For deployment beyond a trusted LAN, add TLS, stronger session management, and operational hardening.

## Validation
The projects validate user input and handle common operational failures. They are educational internship projects, not production-certified applications.
