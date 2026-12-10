"""Проверки модели самолёта: валидация, сравнение, преобразование."""

from typing import Any

import pytest

from src.models import Aeroplane


def test_aeroplane_initialization() -> None:
    """Корректные данные сохраняются, строки обрезаются от пробелов."""
    aeroplane = Aeroplane("  UAL1621  ", " United States ", 268.79, 10203.18, 10.0, 20.0)

    assert aeroplane.callsign == "UAL1621"
    assert aeroplane.origin_country == "United States"
    assert aeroplane.velocity == 268.79
    assert aeroplane.altitude == 10203.18
    assert aeroplane.longitude == 10.0
    assert aeroplane.latitude == 20.0


@pytest.mark.parametrize(
    "callsign, country",
    [("", "Spain"), ("   ", "Spain"), ("UAL1", ""), ("UAL1", "   ")],
)
def test_empty_text_rejected(callsign: str, country: str) -> None:
    """Пустые позывной и страна недопустимы."""
    with pytest.raises(ValueError, match="непустой строкой"):
        Aeroplane(callsign, country, 100.0, 1000.0)


@pytest.mark.parametrize("velocity", [-1, -0.5, "100", None, True])
def test_invalid_velocity(velocity: Any) -> None:
    """Скорость должна быть неотрицательным числом."""
    with pytest.raises(ValueError, match="Скорость"):
        Aeroplane("UAL1", "Spain", velocity, 1000.0)


@pytest.mark.parametrize("altitude", [-10, "1000", None, float("inf")])
def test_invalid_altitude(altitude: Any) -> None:
    """Высота должна быть конечным неотрицательным числом."""
    with pytest.raises(ValueError, match="Высота"):
        Aeroplane("UAL1", "Spain", 100.0, altitude)


def test_coordinates_can_be_negative() -> None:
    """Долгота и широта могут быть отрицательными."""
    aeroplane = Aeroplane("UAL1", "Spain", 100.0, 1000.0, -3.7, -12.5)

    assert aeroplane.longitude == -3.7
    assert aeroplane.latitude == -12.5


def test_comparison_by_speed_and_altitude() -> None:
    """Самолёты сравниваются сначала по скорости, затем по высоте."""
    slow = Aeroplane("A1", "Spain", 100.0, 9000.0)
    fast = Aeroplane("A2", "Spain", 200.0, 5000.0)

    assert slow < fast
    assert slow <= fast
    assert fast > slow
    assert fast >= slow


def test_comparison_equal_speed_different_altitude() -> None:
    """При равной скорости сравнивается высота."""
    low = Aeroplane("A1", "Spain", 100.0, 5000.0)
    high = Aeroplane("A2", "Spain", 100.0, 8000.0)

    assert low < high
    assert high > low
    assert not low == high


def test_equality() -> None:
    """Одинаковые самолёты равны, разные — нет."""
    first = Aeroplane("A1", "Spain", 100.0, 5000.0)
    same = Aeroplane("A1", "Spain", 100.0, 5000.0)
    other = Aeroplane("A2", "Spain", 100.0, 5000.0)

    assert first == same
    assert first != other
    assert first.__eq__("not an aeroplane") is NotImplemented


def test_hash() -> None:
    """Равные самолёты схлопываются в множестве, разные — нет."""
    first = Aeroplane("A1", "Spain", 100.0, 5000.0)
    same = Aeroplane("A1", "Spain", 100.0, 5000.0)
    different = Aeroplane("A1", "Spain", 200.0, 9000.0)

    assert len({first, same}) == 1
    assert len({first, different}) == 2


def test_comparison_with_other_type_returns_not_implemented() -> None:
    """Сравнение с посторонним объектом возвращает NotImplemented."""
    aeroplane = Aeroplane("A1", "Spain", 100.0, 5000.0)

    for method in ("__lt__", "__le__", "__gt__", "__ge__"):
        assert getattr(aeroplane, method)("not an aeroplane") is NotImplemented


def test_cast_to_object_list() -> None:
    """Корректные записи преобразуются, некорректные пропускаются."""
    data: list[dict[str, Any]] = [
        {
            "callsign": "UAL1",
            "origin_country": "United States",
            "velocity": 250.0,
            "baro_altitude": 10000.0,
            "longitude": 1.0,
            "latitude": 2.0,
        },
        {"callsign": "", "origin_country": "Spain", "velocity": 100.0, "baro_altitude": 1000.0},
        {"callsign": "BAD", "origin_country": "Spain", "velocity": None, "baro_altitude": 1000.0},
    ]

    aeroplanes = Aeroplane.cast_to_object_list(data)

    assert len(aeroplanes) == 1
    assert aeroplanes[0].callsign == "UAL1"


def test_from_api_requires_callsign() -> None:
    """Запись без позывного не превращается в самолёт."""
    with pytest.raises(ValueError, match="нет позывного"):
        Aeroplane.from_api({"origin_country": "Spain", "velocity": 100.0, "baro_altitude": 1000.0})


def test_to_dict() -> None:
    """to_dict возвращает все атрибуты самолёта."""
    aeroplane = Aeroplane("UAL1", "Spain", 100.0, 1000.0, 1.0, 2.0)

    assert aeroplane.to_dict() == {
        "callsign": "UAL1",
        "origin_country": "Spain",
        "velocity": 100.0,
        "altitude": 1000.0,
        "longitude": 1.0,
        "latitude": 2.0,
    }


def test_repr_and_str() -> None:
    """Строковые представления содержат ключевые данные."""
    aeroplane = Aeroplane("UAL1", "Spain", 100.0, 1000.0)

    assert "UAL1" in repr(aeroplane)
    assert "Spain" in repr(aeroplane)
    assert "скорость 100.0" in str(aeroplane)
    assert "высота 1000" in str(aeroplane)
