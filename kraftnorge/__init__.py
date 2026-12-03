"""Kraftsimulator for Norge: datagrunnlag og sonemodell (forstudie)."""

from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
DATA = ROT / "data"
FRAM = ROT / "eksterne_data" / "fram_demo_v0.2"
OMRAADER = ["NO1", "NO2", "NO3", "NO4", "NO5"]
SVERIGE = ["SE1", "SE2", "SE3", "SE4"]
