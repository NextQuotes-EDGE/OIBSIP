"""Entry point for the chat client.

Run from the chat_application directory:
    python -m client.main
"""
from __future__ import annotations

import os
import sys

# Allow running as: python client/main.py
if __package__ is None or __package__ == "":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from client.app import run


if __name__ == "__main__":
    run()
