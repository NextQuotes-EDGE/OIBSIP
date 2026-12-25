"""Entry point for the BMI Calculator and Health Record Tracker."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from ui.app import run


if __name__ == "__main__":
    run()
