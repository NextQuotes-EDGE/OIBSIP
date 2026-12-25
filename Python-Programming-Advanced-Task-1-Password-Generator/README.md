# Secure Random Password Generator

![Password generator screenshot](docs/screenshots/password_generator.png)

## Overview
A desktop password generator built with Python and Tkinter. It generates strong, unpredictable passwords using Python's cryptographically secure `secrets` module.

## Objectives
- Generate secure random passwords with configurable rules.
- Provide a clear desktop UI with strength feedback and clipboard support.
- Keep generated passwords session-only (no persistence, no logging).

## Technology stack
- Python 3.10+
- Tkinter / ttk
- `secrets` (cryptographic randomness)
- `unittest` for tests

## Features
- Configurable length (8–256).
- Character categories: uppercase, lowercase, numbers, symbols.
- At least two categories required.
- Guarantees at least one character from every selected category.
- Option to exclude ambiguous characters (`0`, `O`, `1`, `l`, `I`, `|`, quotes).
- Strength indicator (Weak / Medium / Strong) as a **heuristic only**.
- Copy to clipboard with confirmation and error handling.
- Recent session history (last 5 only), cleared on exit.
- No password persistence, no network calls, no password logging.

## Installation
No third-party dependencies are required.

```bash
python --version   # should be 3.10+
```

On Linux, install Tkinter if needed:

```bash
sudo apt-get install python3-tk
```

## How to run
From the `password_generator` directory:

```bash
python main.py
```

## How to use
1. Choose password length.
2. Select at least two character categories.
3. Optionally enable ambiguous-character exclusion.
4. Click **Generate**.
5. Click **Copy** to copy the password to the clipboard.
6. The last 5 generated passwords appear in the session history list.

## Architecture
- `core/generator.py` — validation, secure generation, strength heuristic (pure logic, testable).
- `ui/app.py` — Tkinter interface; handles user actions and clipboard.
- `main.py` — application entry point.

## Security considerations
- Uses `secrets.choice` and `secrets.randbelow` for generation/shuffling; never uses `random`.
- Enforces length/category constraints before generation.
- Does not write passwords to disk, databases, logs, or network services.
- Clears in-memory session history on close and attempts to clear clipboard.
- Strength label is explicitly a heuristic, not a formal security guarantee.

## Known limitations
- Clipboard contents may be accessible to other processes on the same user session (OS limitation).
- The strength indicator is heuristic and does not model real attacker behavior.
- No password manager integration.

## Testing
Run from the `password_generator` directory:

```bash
python -m unittest discover -s tests -v
```
