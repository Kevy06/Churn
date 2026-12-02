"""Isola temporarios no projeto, inclusive em ambientes Windows restritos."""
from pathlib import Path
from uuid import uuid4


def pytest_configure(config):
    if config.option.basetemp is None:
        config.option.basetemp = str(Path(__file__).resolve().parent / f'.pytest_tmp_{uuid4().hex}')
