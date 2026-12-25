"""Entry point for the Secure Password Generator."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from ui.app import run


if __name__ == "__main__":
    run()
