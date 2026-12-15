# Hybrydowy system ekspertowy z logiką rozmytą – szklarnia

System rekomenduje nastawy **nawadniania**, **wietrzników** i **ogrzewania** w szklarni
na podstawie odczytów czujników. Łączy trzy warstwy:

| Warstwa | Zadanie |
|---|---|
| Baza wiedzy eksperckiej (reguły ostre) | profile upraw, alarm przymrozku, ochrona przed wiatrem, walidacja czujników |
| Moduł rozmyty (Mamdani) | płynne wyliczanie nastaw z 5 reguł IF-THEN |
| Moduł objaśniający | lista aktywnych reguł z uzasadnieniem |

## Uruchomienie

```bash
pip install -r requirements.txt
python main.py --demo                                   # 5 scenariuszy demonstracyjnych
python main.py -t 30 --rh 88 --wp 22 -s 750             # własne odczyty
python main.py -t 24 --rh 75 --wp 35 -s 400 --uprawa ogorek --wiatr 18 --wykresy
python -m pytest                                        # testy
```

## Zmienne

**Wejścia:** temperatura T [°C], wilgotność powietrza RH [%], wilgotność podłoża WP [%],
nasłonecznienie S [W/m²]; dodatkowo prędkość wiatru (tylko warstwa ekspercka).

**Wyjścia:** nawadnianie N [% dawki], otwarcie wietrzników W [%], ogrzewanie O [%].

![Funkcje przynależności](docs/funkcje_przynaleznosci.png)

## Reguły rozmyte

| Nr | Reguła |
|---|---|
| R1 | IF T Wysoka AND RH Wysoka THEN W Pełne |
| R2 | IF WP Sucha AND S Silne THEN N Duże |
| R3 | IF WP Mokra AND RH Wysoka THEN N Brak |
| R4 | IF T Niska AND S Słabe THEN O Intensywne AND W Zamknięte |
| R5 | IF T Optymalna AND RH Optymalna AND WP Optymalna THEN N Małe AND W Częściowe AND O Wyłączone |

Wnioskowanie: AND = min, OR = max, implikacja = min, agregacja = max, wyostrzanie = środek ciężkości.

## Reguły ostre (warstwa ekspercka)

- **E1** – T < 5 °C: ogrzewanie 100 %, wietrzniki 0 %, alarm przymrozku.
- **E2** – wiatr > 15 m/s: wietrzniki maksymalnie 10 %.
- **E3** – profil uprawy przesuwa zbiory T i RH (ogórek: +2 °C / +5 %, sałata: −4 °C).
- Gdy dla wyjścia nie zadziała żadna reguła rozmyta, przyjmowana jest wartość domyślna 0 %.

## Przykład

T = 30 °C, RH = 88 %, WP = 22 %, S = 750 W/m²: R1 = 0,67, R2 = 0,75
→ **nawadnianie ≈ 85,9 %, wietrzniki ≈ 88,0 %, ogrzewanie 0 %**.

![Wynik wnioskowania](docs/wynik_wnioskowania.png)

## Struktura

```
greenhouse/
  membership.py      funkcje przynależności tri/trap
  fuzzy_engine.py    silnik Mamdaniego
  knowledge_base.py  zmienne, zbiory, reguły, profile upraw
  system.py          warstwa ekspercka + objaśnienia
  plots.py           wykresy
main.py              CLI
tests/               testy pytest
```
