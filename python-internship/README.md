# Python Programming Internship — Advanced Project Implementation

This directory contains three independent Python desktop applications built to the internship's advanced-tier requirements.

## Projects

### 1. Secure Random Password Generator (`password_generator/`)
A Tkinter desktop app that generates cryptographically secure passwords using Python's `secrets` module.

- Configurable length (8–256), character categories, ambiguous-character exclusion.
- Guarantees at least one character from each selected category.
- Strength indicator (Weak/Medium/Strong) — heuristic only.
- Clipboard copy with confirmation/error handling.
- Session-only recent history (last 5), cleared on close. No password persistence/logging.

Run:
```bash
cd password_generator
python main.py
```

### 2. BMI Calculator & Health Record Tracker (`bmi_tracker/`)
A Tkinter desktop app for BMI calculation, classification, and local history tracking.

- Validates name/weight/height; calculates BMI = kg/m² (2 decimals).
- Categories: Underweight / Normal / Overweight / Obese with color feedback.
- Multi-user records stored locally in SQLite (`data/bmi_records.db`).
- History table and Matplotlib BMI trend chart per user.

Run:
```bash
cd bmi_tracker
python -m pip install -r requirements.txt
python main.py
```

### 3. Real-Time Multi-User Chat Application (`chat_application/`)
A TCP client-server chat app with Tkinter client, threaded server, and SQLite persistence.

- User registration/login (PBKDF2-HMAC-SHA256 + random salt, constant-time verification).
- Real-time room-based messaging, message history, timestamps, emoji shortcodes.
- In-app new-message notification when unfocused.
- Input validation, rate limiting, safe JSON parsing, connection limits.

Run (start server first):
```bash
cd chat_application
python -m server.main --host 127.0.0.1 --port 5050
# in another terminal:
python -m client.main
```

**Security warning:** chat uses plaintext TCP (no TLS). Use only on a trusted local network. Do not expose to the public internet. TLS/stronger session management is required for untrusted networks.

## Documentation
- `docs/architecture.md` — architecture and data flows.
- `docs/security.md` — security controls and limitations.
- `docs/testing-report.md` — tests executed, results, defects/fixes, limitations.
- `shared_ui/theme.py` — shared typography, component states, palette tokens, and themed scrollbars.
- `docs/screenshots/` — runtime captures of the refined interfaces:
  - [Password generator](docs/screenshots/password_generator.png)
  - [BMI tracker](docs/screenshots/bmi_tracker.png)
  - [Chat client](docs/screenshots/chat_client.png)

The password generator uses an emerald dark palette, the BMI tracker a bright
blue healthcare palette, and the chat client an indigo dark palette. All
generated demo content in the screenshots is non-sensitive; no passwords or
personal health records are included.

## Testing
Run tests per project:

```bash
cd password_generator && python -m unittest discover -s tests -v
cd bmi_tracker && python -m unittest discover -s tests -v
cd chat_application && python -m unittest discover -s tests -v
```

## Notes
- Python 3.10+ required. Tkinter required for GUI apps (`python3-tk` on Linux).
- Only `matplotlib` is an external dependency (BMI tracker).
- All projects are independently runnable.
- These are educational projects, not production-certified systems.
