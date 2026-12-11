#!/usr/bin/env python3
"""Meridian Therapeutics app: python app.py [--port 8003] [--dry-run]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vertical
from _core import server
if __name__ == "__main__":
    server.serve(vertical, Path(__file__).parent)
