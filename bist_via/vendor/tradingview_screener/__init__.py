"""Import stub — not the real tradingview-screener package.

PyPI returned 404 for `tradingview-screener` on 2026-12-02 (Europe/Istanbul).
borsapy 0.11.0 imports Query/col at package import time.

This stub lets `import borsapy` and Ticker/Index/EVDS load. Calling Query or
col raises. Screener/scan is blocked until a real distribution exists.
"""


class Query:
    def __init__(self, *args, **kwargs):
        raise RuntimeError(
            "tradingview-screener is not installed (missing from PyPI). "
            "This is a BIST-VIA import stub, not a working screener."
        )


def col(*args, **kwargs):
    raise RuntimeError(
        "tradingview-screener is not installed (missing from PyPI). "
        "This is a BIST-VIA import stub, not a working screener."
    )
