"""Interfejs wiersza poleceń systemu ekspertowego dla szklarni.

Przykłady:
    python main.py --demo
    python main.py -t 30 --rh 88 --wp 22 -s 750
    python main.py -t 24 --rh 75 --wp 35 -s 400 --uprawa ogorek --wykresy
"""

from __future__ import annotations

import argparse

from greenhouse import GreenhouseExpertSystem, SensorReadings
from greenhouse.knowledge_base import CROP_PROFILES

DEMO_SCENARIOS = [
    ("Gorący, wilgotny i słoneczny dzień, suche podłoże", "pomidor", SensorReadings(30, 88, 22, 750)),
    ("Optymalne warunki", "pomidor", SensorReadings(22, 70, 35, 450)),
    ("Zimna noc z przymrozkiem i wichurą", "pomidor", SensorReadings(3, 75, 38, 20, wind_speed=18)),
    ("Przelane podłoże przy wysokiej wilgotności", "pomidor", SensorReadings(21, 92, 52, 250)),
    ("Ogórek w ciepłej szklarni", "ogorek", SensorReadings(24, 75, 35, 450)),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Hybrydowy system ekspertowy (logika rozmyta) dla szklarni")
    parser.add_argument("-t", "--temperatura", type=float, help="temperatura powietrza [°C]")
    parser.add_argument("--rh", type=float, help="wilgotność względna powietrza [%%]")
    parser.add_argument("--wp", type=float, help="wilgotność podłoża [%% obj.]")
    parser.add_argument("-s", "--slonce", type=float, help="natężenie promieniowania [W/m²]")
    parser.add_argument("--wiatr", type=float, default=0.0, help="prędkość wiatru [m/s]")
    parser.add_argument("--uprawa", choices=list(CROP_PROFILES), default="pomidor")
    parser.add_argument("--demo", action="store_true", help="uruchom scenariusze demonstracyjne")
    parser.add_argument("--wykresy", action="store_true", help="zapisz wykresy PNG do bieżącego katalogu")
    args = parser.parse_args()

    if args.demo:
        for i, (title, crop, readings) in enumerate(DEMO_SCENARIOS, 1):
            print(f"\n=== Scenariusz {i}: {title} ===")
            print(f"Odczyty: {readings}")
            print(GreenhouseExpertSystem(crop).recommend(readings).explain())
        return

    if None in (args.temperatura, args.rh, args.wp, args.slonce):
        parser.error("podaj -t, --rh, --wp i -s albo użyj --demo")

    system = GreenhouseExpertSystem(args.uprawa)
    readings = SensorReadings(args.temperatura, args.rh, args.wp, args.slonce, args.wiatr)
    rec = system.recommend(readings)
    print(rec.explain())

    if args.wykresy:
        from greenhouse.plots import plot_inference, plot_membership_functions
        print("\nZapisano:", plot_membership_functions(system, "funkcje_przynaleznosci.png"))
        print("Zapisano:", plot_inference(system, rec, "wynik_wnioskowania.png"))


if __name__ == "__main__":
    main()
