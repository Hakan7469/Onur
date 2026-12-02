#!/usr/bin/env python3
"""Print Python, sqlite, and library versions. No network."""

from __future__ import annotations

import importlib
import json
import sqlite3
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

IST = timezone(timedelta(hours=3), name="Europe/Istanbul")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vendor"))


def _ver(mod: str, attr: str = "__version__") -> str:
    try:
        m = importlib.import_module(mod)
    except Exception as exc:
        return f"NOT INSTALLED ({type(exc).__name__}: {exc})"
    value = getattr(m, attr, None)
    if value is None:
        return f"imported ({getattr(m, '__file__', '?')})"
    return str(value)


def main() -> None:
    report = {
        "checked_at": datetime.now(IST).isoformat(),
        "python": sys.version,
        "executable": sys.executable,
        "sqlite_library": sqlite3.sqlite_version,
        "libraries": {
            "pandas": _ver("pandas"),
            "isyatirimhisse": _ver("isyatirimhisse"),
            "borsapy": _ver("borsapy"),
            "pymupdf": _ver("pymupdf"),
            "fitz": _ver("fitz", "VersionBind") if True else None,
            "requests": _ver("requests"),
            "httpx": _ver("httpx"),
            "openpyxl": _ver("openpyxl"),
            "python-dotenv": _ver("dotenv"),
            "evds": _ver("evds"),
            "evdsAPI": _ver("evds"),
            "tradingview_screener": _ver("tradingview_screener"),
        },
        "borsapy_submodules": {},
        "notes": [
            "sqlite3 is stdlib; no pip package.",
            "KAP has no official pip client in this env.",
            "EVDS official Python package was not installed (EVDS2-era).",
        ],
    }
    try:
        import fitz

        report["libraries"]["pymupdf_fitz"] = str(getattr(fitz, "VersionBind", fitz.__doc__))
        report["libraries"]["pymupdf_version"] = str(getattr(fitz, "version", None))
    except Exception as exc:
        report["libraries"]["pymupdf_fitz"] = f"fail: {exc}"

    for name in ("borsapy.ticker", "borsapy.index", "borsapy.evds", "borsapy._providers.kap"):
        try:
            importlib.import_module(name)
            report["borsapy_submodules"][name] = "ok"
        except Exception as exc:
            report["borsapy_submodules"][name] = f"{type(exc).__name__}: {exc}"

    try:
        import borsapy  # noqa: F401

        report["libraries"]["borsapy_top_level_import"] = "ok"
    except Exception as exc:
        report["libraries"]["borsapy_top_level_import"] = f"{type(exc).__name__}: {exc}"

    print(json.dumps(report, indent=2, ensure_ascii=False))
    out = ROOT / "data" / "env_check.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
