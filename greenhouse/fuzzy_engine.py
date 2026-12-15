"""Minimalny silnik wnioskowania rozmytego typu Mamdani.

- AND = minimum, OR = maksimum
- implikacja = minimum (obcięcie zbioru wyjściowego)
- agregacja = maksimum
- wyostrzanie = środek ciężkości (centroid)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .membership import MembershipFn


@dataclass
class FuzzyVariable:
    name: str
    label: str
    unit: str
    universe: tuple[float, float]
    sets: dict[str, MembershipFn]
    resolution: int = 1001

    def clip(self, value: float) -> float:
        lo, hi = self.universe
        return float(min(max(value, lo), hi))

    def fuzzify(self, value: float) -> dict[str, float]:
        x = self.clip(value)
        return {term: float(mf(x)) for term, mf in self.sets.items()}

    def grid(self) -> np.ndarray:
        return np.linspace(*self.universe, self.resolution)


@dataclass
class Rule:
    rule_id: str
    conditions: list[tuple[str, str]]
    consequents: list[tuple[str, str]]
    operator: str = "AND"
    justification: str = ""

    def __post_init__(self) -> None:
        if self.operator not in ("AND", "OR"):
            raise ValueError("operator musi być 'AND' albo 'OR'")

    def strength(self, memberships: dict[str, dict[str, float]]) -> float:
        degrees = [memberships[var][term] for var, term in self.conditions]
        return min(degrees) if self.operator == "AND" else max(degrees)

    def describe(self, variables: dict[str, FuzzyVariable]) -> str:
        op = " AND " if self.operator == "AND" else " OR "
        cond = op.join(f"{variables[v].label} jest {t}" for v, t in self.conditions)
        cons = " AND ".join(f"{variables[v].label} jest {t}" for v, t in self.consequents)
        return f"IF {cond} THEN {cons}"


@dataclass
class InferenceResult:
    memberships: dict[str, dict[str, float]]
    rule_strengths: dict[str, float]
    aggregated: dict[str, np.ndarray]
    crisp: dict[str, float | None] = field(default_factory=dict)


class MamdaniSystem:
    def __init__(self, inputs: list[FuzzyVariable], outputs: list[FuzzyVariable], rules: list[Rule]):
        self.inputs = {v.name: v for v in inputs}
        self.outputs = {v.name: v for v in outputs}
        self.rules = rules
        self._validate()

    @property
    def variables(self) -> dict[str, FuzzyVariable]:
        return {**self.inputs, **self.outputs}

    def _validate(self) -> None:
        for rule in self.rules:
            for var, term in rule.conditions:
                if var not in self.inputs or term not in self.inputs[var].sets:
                    raise ValueError(f"{rule.rule_id}: nieznany warunek {var}={term}")
            for var, term in rule.consequents:
                if var not in self.outputs or term not in self.outputs[var].sets:
                    raise ValueError(f"{rule.rule_id}: nieznany wniosek {var}={term}")

    def infer(self, values: dict[str, float]) -> InferenceResult:
        missing = set(self.inputs) - set(values)
        if missing:
            raise ValueError(f"Brak wartości wejściowych: {sorted(missing)}")

        # 1. Rozmywanie
        memberships = {name: var.fuzzify(values[name]) for name, var in self.inputs.items()}

        # 2. Aktywacja reguł, 3. implikacja (min) i agregacja (max)
        aggregated = {name: np.zeros(var.resolution) for name, var in self.outputs.items()}
        strengths: dict[str, float] = {}
        for rule in self.rules:
            alpha = rule.strength(memberships)
            strengths[rule.rule_id] = alpha
            if alpha <= 0:
                continue
            for var_name, term in rule.consequents:
                var = self.outputs[var_name]
                clipped = np.minimum(alpha, var.sets[term](var.grid()))
                aggregated[var_name] = np.maximum(aggregated[var_name], clipped)

        # 4. Wyostrzanie metodą środka ciężkości
        crisp: dict[str, float | None] = {}
        for name, var in self.outputs.items():
            mu = aggregated[name]
            area = np.trapezoid(mu, var.grid())
            crisp[name] = float(np.trapezoid(mu * var.grid(), var.grid()) / area) if area > 0 else None

        return InferenceResult(memberships, strengths, aggregated, crisp)
