"""Funkcje przynależności (trójkątne i trapezowe)."""

from __future__ import annotations

from typing import Callable

import numpy as np

MembershipFn = Callable[[np.ndarray | float], np.ndarray | float]


def trap(a: float, b: float, c: float, d: float) -> MembershipFn:
    """Funkcja trapezowa trap(a, b, c, d).

    Rośnie od a do b, ma wartość 1 na [b, c] i maleje od c do d.
    Gdy a == b (lub c == d), zbocze jest pionowe, co pozwala zbudować
    zbiory „otwarte” na krańcach przestrzeni rozważań.
    """
    if not a <= b <= c <= d:
        raise ValueError(f"Wymagane a <= b <= c <= d, otrzymano {(a, b, c, d)}")

    def mf(x):
        x = np.asarray(x, dtype=float)
        y = np.zeros_like(x)
        y = np.where((x >= b) & (x <= c), 1.0, y)
        if b > a:
            rising = (x > a) & (x < b)
            y = np.where(rising, (x - a) / (b - a), y)
        if d > c:
            falling = (x > c) & (x < d)
            y = np.where(falling, (d - x) / (d - c), y)
        return y if y.ndim else float(y)

    mf.params = ("trap", (a, b, c, d))  # type: ignore[attr-defined]
    return mf


def tri(a: float, b: float, c: float) -> MembershipFn:
    """Funkcja trójkątna tri(a, b, c) – szczególny przypadek trapezu."""
    mf = trap(a, b, b, c)
    mf.params = ("tri", (a, b, c))  # type: ignore[attr-defined]
    return mf


def shifted(mf: MembershipFn, offset: float) -> MembershipFn:
    """Zwraca tę samą funkcję przesuniętą o `offset` wzdłuż osi X."""
    kind, params = mf.params  # type: ignore[attr-defined]
    new = tuple(p + offset for p in params)
    return trap(*new) if kind == "trap" else tri(*new)
