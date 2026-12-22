"""Start the local API with demo data from any directory:  python backend/run.py"""
import os
import runpy
import sys
from pathlib import Path

os.chdir(Path(__file__).parent)
sys.argv.append("--seed")
runpy.run_module("scripts.dev", run_name="__main__")
