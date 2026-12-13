import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

if getattr(sys, "frozen", False):
    DATA_DIR = Path(
        os.environ.get(
            "LOCALAPPDATA",
            Path.home() / "AppData" / "Local"
        )
    ) / "PalcoEmCena"
else:
    DATA_DIR = BASE_DIR

INSTANCE_DIR = DATA_DIR / "instance"
INSTANCE_DIR.mkdir(parents=True, exist_ok=True)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "chave-apenas-para-desenvolvimento")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{(INSTANCE_DIR / 'palco.db').as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
