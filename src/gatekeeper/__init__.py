"""Gatekeeper. Importing the package points tau2 at the airline data copied into data/ (tau2 installed from git
ships no data; it reads TAU2_DATA_DIR once, when first imported)."""

import os
from pathlib import Path

os.environ.setdefault("TAU2_DATA_DIR", str(Path(__file__).resolve().parents[2] / "data"))
