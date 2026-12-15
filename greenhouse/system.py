"""Hybrydowy system ekspertowy: warstwa reguł ostrych + moduł rozmyty + objaśnienia."""

from __future__ import annotations

from dataclasses import dataclass, field

from .fuzzy_engine import InferenceResult, MamdaniSystem
from .knowledge_base import CROP_PROFILES, RULES, CropProfile, build_inputs, build_outputs

FROST_THRESHOLD_C = 5.0   # E1
WIND_LIMIT_MS = 15.0      # E2
WIND_MAX_VENT = 10.0      # E2
DEFAULTS = {"N": 0.0, "W": 0.0, "O": 0.0}


@dataclass
class SensorReadings:
    temperature: float          # °C
    humidity: float             # % RH
    substrate_moisture: float   # % obj.
    solar_radiation: float      # W/m²
    wind_speed: float = 0.0     # m/s (tylko dla warstwy eksperckiej)

    def as_fuzzy_inputs(self) -> dict[str, float]:
        return {"T": self.temperature, "RH": self.humidity,
                "WP": self.substrate_moisture, "S": self.solar_radiation}


@dataclass
class Recommendation:
    crop: str
    irrigation: float
    ventilation: float
    heating: float
    fired_rules: list[tuple[str, float, str, str]]      # (id, stopień, treść, uzasadnienie)
    expert_actions: list[str] = field(default_factory=list)
    alarms: list[str] = field(default_factory=list)
    fuzzy: InferenceResult | None = None

    def explain(self) -> str:
        lines = [f"Rekomendacja dla uprawy: {self.crop}",
                 f"  • nawadnianie:         {self.irrigation:5.1f} % dawki",
                 f"  • otwarcie wietrzników: {self.ventilation:5.1f} %",
                 f"  • ogrzewanie:          {self.heating:5.1f} %"]
        for alarm in self.alarms:
            lines.append(f"  ⚠ ALARM: {alarm}")
        lines.append("Uzasadnienie (aktywne reguły rozmyte):")
        if self.fired_rules:
            for rid, alpha, text, why in self.fired_rules:
                lines.append(f"  {rid} [{alpha:.2f}] {text}\n       → {why}")
        else:
            lines.append("  brak aktywnych reguł rozmytych")
        if self.expert_actions:
            lines.append("Działania warstwy eksperckiej:")
            lines.extend(f"  - {a}" for a in self.expert_actions)
        return "\n".join(lines)


class GreenhouseExpertSystem:
    def __init__(self, crop: str = "pomidor"):
        if crop not in CROP_PROFILES:
            raise ValueError(f"Nieznana uprawa '{crop}'. Dostępne: {', '.join(CROP_PROFILES)}")
        self.profile: CropProfile = CROP_PROFILES[crop]
        self.fuzzy = MamdaniSystem(build_inputs(self.profile), build_outputs(), RULES)

    def recommend(self, readings: SensorReadings) -> Recommendation:
        self._validate(readings)
        actions: list[str] = []
        alarms: list[str] = []

        # Moduł rozmyty
        result = self.fuzzy.infer(readings.as_fuzzy_inputs())
        out: dict[str, float] = {}
        for name, value in result.crisp.items():
            if value is None:
                out[name] = DEFAULTS[name]
                label = self.fuzzy.outputs[name].label
                actions.append(f"{label}: żadna reguła nie zadziałała – wartość domyślna {DEFAULTS[name]:.0f} %")
            else:
                out[name] = value

        # Reguły ostre (nadpisują wynik rozmyty)
        if readings.temperature < FROST_THRESHOLD_C:  # E1
            out["O"], out["W"] = 100.0, 0.0
            alarms.append(f"ryzyko przymrozku (T = {readings.temperature:.1f} °C < {FROST_THRESHOLD_C:.0f} °C)")
            actions.append("E1: ogrzewanie 100 %, wietrzniki zamknięte")
        if readings.wind_speed > WIND_LIMIT_MS and out["W"] > WIND_MAX_VENT:  # E2
            actions.append(f"E2: silny wiatr ({readings.wind_speed:.1f} m/s) – wietrzniki ograniczone "
                           f"z {out['W']:.1f} % do {WIND_MAX_VENT:.0f} %")
            out["W"] = WIND_MAX_VENT
        if self.profile.temperature_offset or self.profile.humidity_offset:  # E3
            actions.append(f"E3: profil uprawy '{self.profile.name}' – przesunięcie zbiorów "
                           f"T o {self.profile.temperature_offset:+.0f} °C, RH o {self.profile.humidity_offset:+.0f} %")

        fired = [(r.rule_id, result.rule_strengths[r.rule_id], r.describe(self.fuzzy.variables), r.justification)
                 for r in self.fuzzy.rules if result.rule_strengths[r.rule_id] > 0]
        fired.sort(key=lambda item: item[1], reverse=True)

        return Recommendation(self.profile.name, out["N"], out["W"], out["O"],
                              fired, actions, alarms, result)

    @staticmethod
    def _validate(r: SensorReadings) -> None:
        checks = {"temperatura": (r.temperature, -30, 60), "wilgotność": (r.humidity, 0, 100),
                  "wilgotność podłoża": (r.substrate_moisture, 0, 100),
                  "nasłonecznienie": (r.solar_radiation, 0, 1500), "wiatr": (r.wind_speed, 0, 60)}
        for name, (value, lo, hi) in checks.items():
            if value is None or not lo <= value <= hi:
                raise ValueError(f"Nieprawidłowy odczyt czujnika ({name}): {value} – możliwa awaria czujnika")
