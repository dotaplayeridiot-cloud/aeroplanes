"""Проверки интеграции с Nominatim и OpenSky (сеть замокирована)."""

from typing import Any
from unittest.mock import Mock

import pytest
import requests

from src.api import OPENSKY_URL, AeroplanesAPI

BBOX_PAYLOAD = [{"boundingbox": ["36.0", "43.8", "-9.5", "3.3"]}]
STATE = [
    "abc123",
    "UAL1  ",
    "United States",
    1,
    2,
    3.0,
    4.0,
    10000.0,
    False,
    250.0,
    90.0,
    0.0,
    None,
    10100.0,
    "1200",
    False,
    0,
]
STATES_PAYLOAD = {"time": 1, "states": [STATE]}


def make_api() -> tuple[AeroplanesAPI, Mock]:
    """Создать API-клиент с подменённой сессией requests."""
    api = AeroplanesAPI()
    session = Mock()
    api.session = session
    return api, session


def test_bounding_box() -> None:
    """Координаты страны возвращаются в порядке юг, север, запад, восток."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=BBOX_PAYLOAD))

    assert api.get_country_bounding_box("Spain") == (36.0, 43.8, -9.5, 3.3)
    assert session.get.call_args.kwargs["params"]["q"] == "Spain"


def test_bounding_box_empty_country() -> None:
    """Пустое название страны отклоняется до запроса."""
    api, session = make_api()

    with pytest.raises(ValueError, match="не может быть пустым"):
        api.get_country_bounding_box("  ")

    session.get.assert_not_called()


def test_bounding_box_country_not_found() -> None:
    """Пустой ответ Nominatim означает, что страна не найдена."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=[]))

    with pytest.raises(ValueError, match="не найдена"):
        api.get_country_bounding_box("Atlantis")


def test_bounding_box_without_coordinates() -> None:
    """Ответ без boundingbox считается ошибкой данных."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=[{"display_name": "Spain"}]))

    with pytest.raises(ValueError, match="не найдены координаты"):
        api.get_country_bounding_box("Spain")


def test_bounding_box_invalid_numbers() -> None:
    """Нечисловые координаты приводят к ValueError."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(return_value=[{"boundingbox": ["a", "b", "c", "d"]}]))

    with pytest.raises(ValueError, match="Некорректные координаты"):
        api.get_country_bounding_box("Spain")


def test_bounding_box_network_error() -> None:
    """Ошибка сети оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.side_effect = requests.RequestException("network")

    with pytest.raises(RuntimeError, match="Не удалось получить координаты"):
        api.get_country_bounding_box("Spain")


def test_bounding_box_bad_json() -> None:
    """Некорректный JSON от Nominatim оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.return_value = Mock(json=Mock(side_effect=ValueError("bad json")))

    with pytest.raises(RuntimeError, match="некорректный JSON"):
        api.get_country_bounding_box("Spain")


def test_get_aeroplanes() -> None:
    """Самолёты запрашиваются по координатам страны и приводятся к словарям."""
    api, session = make_api()
    session.get.side_effect = [
        Mock(json=Mock(return_value=BBOX_PAYLOAD)),
        Mock(json=Mock(return_value=STATES_PAYLOAD)),
    ]

    aeroplanes = api.get_aeroplanes("Spain")

    assert len(aeroplanes) == 1
    assert aeroplanes[0]["callsign"] == "UAL1  "
    assert aeroplanes[0]["baro_altitude"] == 10000.0
    second_call = session.get.call_args_list[1]
    assert second_call.args[0] == OPENSKY_URL
    assert second_call.kwargs["params"] == {"lamin": 36.0, "lamax": 43.8, "lomin": -9.5, "lomax": 3.3}


def test_get_aeroplanes_empty() -> None:
    """Пустой список состояний даёт пустой результат."""
    api, session = make_api()
    session.get.side_effect = [
        Mock(json=Mock(return_value=BBOX_PAYLOAD)),
        Mock(json=Mock(return_value={"states": None})),
    ]

    assert api.get_aeroplanes("Spain") == []


def test_get_aeroplanes_skips_broken_states() -> None:
    """Некорректные элементы ответа пропускаются."""
    payload: dict[str, Any] = {"states": [["too", "short"], "not a list", STATE]}
    api, session = make_api()
    session.get.side_effect = [Mock(json=Mock(return_value=BBOX_PAYLOAD)), Mock(json=Mock(return_value=payload))]

    assert len(api.get_aeroplanes("Spain")) == 1


def test_get_aeroplanes_network_error() -> None:
    """Ошибка сети при запросе OpenSky оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.side_effect = [
        Mock(json=Mock(return_value=BBOX_PAYLOAD)),
        requests.RequestException("network"),
    ]

    with pytest.raises(RuntimeError, match="Не удалось получить данные"):
        api.get_aeroplanes("Spain")


def test_get_aeroplanes_bad_json() -> None:
    """Некорректный JSON от OpenSky оборачивается в RuntimeError."""
    api, session = make_api()
    session.get.side_effect = [
        Mock(json=Mock(return_value=BBOX_PAYLOAD)),
        Mock(json=Mock(side_effect=ValueError("bad json"))),
    ]

    with pytest.raises(RuntimeError, match="некорректный JSON"):
        api.get_aeroplanes("Spain")
