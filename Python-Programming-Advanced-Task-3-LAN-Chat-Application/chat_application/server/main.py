"""Entry point for running the chat server.

Run from the chat_application directory:
    python -m server.main --host 127.0.0.1 --port 5050
"""
from __future__ import annotations

import os
import sys

# Allow running as: python server/main.py
if __package__ is None or __package__ == "":
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from server.server import main


if __name__ == "__main__":
    main()
