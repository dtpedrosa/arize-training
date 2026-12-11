#!/usr/bin/env python3
"""Headless CLI for Wren Air: python generator.py traces|dataset|prompts|all  [--count N --version v1.0|v2.0 --upload]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vertical
from _core import engine
if __name__ == "__main__":
    engine.main(vertical, Path(__file__).parent)
