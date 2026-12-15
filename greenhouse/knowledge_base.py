"""Baza wiedzy: zmienne lingwistyczne, reguły rozmyte i profile upraw."""

from __future__ import annotations

from dataclasses import dataclass

from .fuzzy_engine import FuzzyVariable, Rule
from .membership import shifted, trap, tri


@dataclass(frozen=True)
class CropProfile:
    """Profil uprawy – przesuwa zbiory temperatury i wilgotności powietrza (reguła E3)."""

    name: str
    temperature_offset: float = 0.0
    humidity_offset: float = 0.0


CROP_PROFILES: dict[str, CropProfile] = {
    "pomidor": CropProfile("pomidor"),
    "ogorek": CropProfile("ogórek", temperature_offset=2.0, humidity_offset=5.0),
    "salata": CropProfile("sałata", temperature_offset=-4.0, humidity_offset=0.0),
}

# ---------------------------------------------------------------- wejścia

BASE_TEMPERATURE = {
    "Niska": trap(0, 0, 12, 18),
    "Optymalna": tri(16, 22, 28),
    "Wysoka": trap(26, 32, 40, 40),
}

BASE_HUMIDITY = {
    "Niska": trap(30, 30, 50, 65),
    "Optymalna": tri(55, 70, 85),
    "Wysoka": trap(80, 90, 100, 100),
}


def _shift_sets(sets, offset):
    """Przesuwa środkowy zbiór i wewnętrzne zbocza zbiorów skrajnych,
    zachowując granice przestrzeni rozważań."""
    if offset == 0:
        return dict(sets)
    result = {}
    for term, mf in sets.items():
        kind, params = mf.params
        if kind == "tri":
            result[term] = shifted(mf, offset)
            continue
        a, b, c, d = params
        if a == b:  # zbiór otwarty z lewej
            result[term] = trap(a, b, c + offset, d + offset)
        else:  # zbiór otwarty z prawej
            result[term] = trap(a + offset, b + offset, c, d)
    return result


def build_inputs(profile: CropProfile) -> list[FuzzyVariable]:
    return [
        FuzzyVariable("T", "temperatura", "°C", (0, 40),
                      _shift_sets(BASE_TEMPERATURE, profile.temperature_offset)),
        FuzzyVariable("RH", "wilgotność powietrza", "%", (30, 100),
                      _shift_sets(BASE_HUMIDITY, profile.humidity_offset)),
        FuzzyVariable("WP", "wilgotność podłoża", "%", (10, 60), {
            "Sucha": trap(10, 10, 20, 30),
            "Optymalna": tri(25, 35, 45),
            "Mokra": trap(40, 50, 60, 60),
        }),
        FuzzyVariable("S", "nasłonecznienie", "W/m²", (0, 1000), {
            "Słabe": trap(0, 0, 150, 300),
            "Umiarkowane": tri(200, 450, 700),
            "Silne": trap(600, 800, 1000, 1000),
        }),
    ]


# ---------------------------------------------------------------- wyjścia

def build_outputs() -> list[FuzzyVariable]:
    return [
        FuzzyVariable("N", "nawadnianie", "% dawki", (0, 100), {
            "Brak": trap(0, 0, 5, 15),
            "Małe": tri(10, 25, 40),
            "Średnie": tri(35, 55, 75),
            "Duże": trap(65, 85, 100, 100),
        }),
        FuzzyVariable("W", "otwarcie wietrzników", "%", (0, 100), {
            "Zamknięte": trap(0, 0, 10, 30),
            "Częściowe": tri(20, 50, 80),
            "Pełne": trap(70, 90, 100, 100),
        }),
        FuzzyVariable("O", "ogrzewanie", "%", (0, 100), {
            "Wyłączone": trap(0, 0, 5, 20),
            "Umiarkowane": tri(15, 45, 75),
            "Intensywne": trap(60, 85, 100, 100),
        }),
    ]


# ---------------------------------------------------------------- reguły

RULES: list[Rule] = [
    Rule("R1", [("T", "Wysoka"), ("RH", "Wysoka")], [("W", "Pełne")],
         justification="gorąco i wilgotno – ryzyko chorób grzybowych (np. szarej pleśni)"),
    Rule("R2", [("WP", "Sucha"), ("S", "Silne")], [("N", "Duże")],
         justification="silne słońce zwiększa transpirację, a podłoże jest suche – ryzyko stresu wodnego"),
    Rule("R3", [("WP", "Mokra"), ("RH", "Wysoka")], [("N", "Brak")],
         justification="nadmiar wody grozi gniciem korzeni i chorobami"),
    Rule("R4", [("T", "Niska"), ("S", "Słabe")], [("O", "Intensywne"), ("W", "Zamknięte")],
         justification="chłodno i pochmurno (lub noc) – ochrona przed wychłodzeniem"),
    Rule("R5", [("T", "Optymalna"), ("RH", "Optymalna"), ("WP", "Optymalna")],
         [("N", "Małe"), ("W", "Częściowe"), ("O", "Wyłączone")],
         justification="warunki optymalne – podtrzymanie stanu"),
]
