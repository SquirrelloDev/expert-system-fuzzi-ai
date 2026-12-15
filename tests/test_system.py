import numpy as np
import pytest

from greenhouse import GreenhouseExpertSystem, SensorReadings
from greenhouse.membership import trap, tri


def test_membership_functions():
    mf = tri(16, 22, 28)
    assert mf(22) == 1.0
    assert mf(19) == pytest.approx(0.5)
    assert mf(30) == 0.0
    left_open = trap(0, 0, 12, 18)
    assert left_open(0) == 1.0
    assert left_open(15) == pytest.approx(0.5)
    assert np.allclose(trap(26, 32, 40, 40)(np.array([26, 29, 40])), [0, 0.5, 1])


def test_worked_example_from_design():
    rec = GreenhouseExpertSystem().recommend(SensorReadings(30, 88, 22, 750))
    strengths = rec.fuzzy.rule_strengths
    assert strengths["R1"] == pytest.approx(2 / 3, abs=1e-3)
    assert strengths["R2"] == pytest.approx(0.75)
    assert strengths["R3"] == strengths["R4"] == strengths["R5"] == 0
    assert rec.irrigation == pytest.approx(85.9, abs=0.2)
    assert rec.ventilation == pytest.approx(88.0, abs=0.2)
    assert rec.heating == 0.0


def test_frost_rule_overrides_fuzzy_output():
    rec = GreenhouseExpertSystem().recommend(SensorReadings(3, 75, 38, 20))
    assert rec.heating == 100.0
    assert rec.ventilation == 0.0
    assert rec.alarms


def test_wind_limits_ventilation():
    rec = GreenhouseExpertSystem().recommend(SensorReadings(32, 95, 35, 500, wind_speed=20))
    assert rec.ventilation == 10.0


def test_wet_substrate_stops_irrigation():
    rec = GreenhouseExpertSystem().recommend(SensorReadings(21, 92, 52, 250))
    assert rec.irrigation < 10


def test_crop_profile_shifts_optimum():
    readings = SensorReadings(24, 75, 35, 450)
    tomato = GreenhouseExpertSystem("pomidor").recommend(readings)
    cucumber = GreenhouseExpertSystem("ogorek").recommend(readings)
    assert cucumber.fuzzy.memberships["T"]["Optymalna"] == 1.0
    assert tomato.fuzzy.memberships["T"]["Optymalna"] < 1.0


def test_invalid_sensor_reading():
    with pytest.raises(ValueError):
        GreenhouseExpertSystem().recommend(SensorReadings(25, 140, 35, 400))
