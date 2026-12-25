# OIBSIP Internship Submissions

Python internship project submissions. Each task is in its own folder following
the `Track-Level-Task-Project` naming convention. Every task folder includes a
project README and its relevant screenshot.

## Submissions

1. [Password Generator](Python-Programming-Advanced-Task-1-Password-Generator/)
   — cryptographically secure password generation with a themed Tkinter UI.
2. [BMI Tracker](Python-Programming-Advanced-Task-2-BMI-Tracker/)
   — BMI calculation, local history, and trend charts.
3. [LAN Chat Application](Python-Programming-Advanced-Task-3-LAN-Chat-Application/)
   — authenticated room-based chat with a Tkinter client.

## Requirements

- Python 3.10+
- Tkinter (Linux may require `python3-tk`)
- Matplotlib for the BMI chart (`pip install -r requirements.txt` in the BMI app directory)

The reusable color palettes and Tkinter styles are in [shared_ui/theme.py](shared_ui/theme.py).
General architecture, security, and testing notes are in [docs/](docs/).

## Run and test

Run each README's instructions from its nested application directory. For
example:

```bash
cd Python-Programming-Advanced-Task-1-Password-Generator/password_generator
python main.py
python -m unittest discover -s tests -v
```

The BMI and chat projects have the same `main.py` / unittest pattern; the chat
server must be started before connecting clients.

Local databases are intentionally not committed. Chat uses plaintext TCP and
should be run only on a trusted LAN.
