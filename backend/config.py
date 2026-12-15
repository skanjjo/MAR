import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "postgresql+psycopg://mar_lite:mar_lite@localhost:5432/mar_lite")
SQLALCHEMY_TRACK_MODIFICATIONS = False
MAX_CONTENT_LENGTH = 64 * 1024
RISK_BOUNDS = tuple(map(float, os.getenv("RISK_BOUNDS", "0.25,0.50,0.75").split(",")))
if len(RISK_BOUNDS) != 3 or not 0 < RISK_BOUNDS[0] < RISK_BOUNDS[1] < RISK_BOUNDS[2] < 1:
    raise ValueError("RISK_BOUNDS must contain three increasing cutoffs between zero and one.")
