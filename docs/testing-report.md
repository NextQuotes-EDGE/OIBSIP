# Testing Report

## Scope
Automated tests and runtime smoke checks were executed for the three
task-folder deliverables:

- `Python-Programming-Advanced-Task-1-Password-Generator`
- `Python-Programming-Advanced-Task-2-BMI-Tracker`
- `Python-Programming-Advanced-Task-3-LAN-Chat-Application`

Environment: Linux, Python 3.13.5, Tkinter available, Matplotlib 3.10.1, local workspace.

## Automated tests executed

### 1) Password Generator
Command (run from `Python-Programming-Advanced-Task-1-Password-Generator/password_generator`):

```bash
python -m unittest discover -s tests -v
```

Result: **PASS** (11 tests)

Covered:
- minimum/maximum length acceptance
- invalid length rejection (too short/too long/non-integer)
- minimum 2 category rule
- required character-category guarantee
- ambiguous-character exclusion
- non-constant generated output across runs
- strength heuristic labels/flag

### 2) BMI Tracker
Command (run from `Python-Programming-Advanced-Task-2-BMI-Tracker/bmi_tracker`):

```bash
python -m unittest discover -s tests -v
```

Result: **PASS** (6 tests)

Covered:
- BMI calculation
- BMI classification boundaries
- invalid measurement/name validation
- multi-user save/retrieve/filtering
- SQLite constraint rejection for invalid values
- history ordering/filter by user

### 3) Chat Application
Command (run from `Python-Programming-Advanced-Task-3-LAN-Chat-Application/chat_application`):

```bash
python -m unittest discover -s tests -v
```

Result: **PASS** (10 tests, 7.959s)

Covered:
- password hash/verify (PBKDF2-HMAC-SHA256, constant-time verification path)
- registration, duplicate username rejection, login success/failure
- message persistence and room-filtered history retrieval
- room name validation and emoji shortcode replacement
- server integration: multiple clients connect, room join, real-time message exchange
- invalid/unauthenticated message handling
- client disconnect resilience (server continues serving other clients)
- history returned on room join

## Runtime/smoke verification

Commands/checks executed:

```bash
python -m py_compile ...   # all project modules (see command log) -> COMPILE_OK
python -c "import tkinter; print('tk ok')"  # -> tk ok
python -c "import matplotlib; print(matplotlib.__version__)"  # -> 3.10.1+dfsg1
```

GUI smoke runs (headless Xvfb, screenshots captured as evidence):
- Password Generator: launched, generated password, screenshot saved to `Python-Programming-Advanced-Task-1-Password-Generator/docs/screenshots/password_generator.png`.
- BMI Tracker: launched, saved test records, loaded history table, screenshot saved to `Python-Programming-Advanced-Task-2-BMI-Tracker/docs/screenshots/bmi_tracker.png`.
- Chat Application: started a local test server, launched client, registered/logged in, joined a room, and exchanged messages; screenshot saved to `Python-Programming-Advanced-Task-3-LAN-Chat-Application/docs/screenshots/chat_client.png`.

## Defects found and fixes applied during implementation
- **Screenshot smoke harness import path:** initial screenshot script used wrong working directory/import path (`ModuleNotFoundError: No module named 'ui'`). Fixed by running scripts from each project root with correct `sys.path`.
- **Chat entry-point robustness:** added `python server/main.py` / `python client/main.py` fallback path handling (in addition to `python -m ...`) so direct execution works. No functional server/client defect observed in automated tests after fix.
- No unresolved failing automated tests remained.

## Known limitations / residual risks
- Chat transport is plaintext TCP (no TLS). Suitable only for trusted LAN; not production-grade and not end-to-end encrypted.
- Clipboard may be readable by other local processes (OS behavior).
- Password strength is heuristic only.
- BMI SQLite DB is local and unencrypted; name-based local separation only (no user authentication).
- Chat in-app notification is Tkinter-based (bell/toast/status), not OS-native notification.
- GUI tests were smoke-tested via Xvfb screenshots; full manual desktop interaction across real multi-host LAN was not performed in this environment.

## Overall result
All required automated tests passed. Core required runtime flows were smoke-verified and screenshots were captured. Remaining items are documented limitations, not failing required features.
