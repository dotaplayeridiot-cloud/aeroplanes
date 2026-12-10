"""Работа с API nominatim.openstreetmap.org и opensky-network.org."""

from abc import ABC, abstractmethod
from typing import Any

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPENSKY_URL = "https://opensky-network.org/api/states/all"
USER_AGENT = "skypro-aeroplanes-coursework/1.0"

STATE_FIELDS = (
    "icao24",
    "callsign",
    "origin_country",
    "time_position",
    "last_contact",
    "longitude",
    "latitude",
    "baro_altitude",
    "on_ground",
    "velocity",
    "true_track",
    "vertical_rate",
    "sensors",
    "geo_altitude",
    "squawk",
    "spi",
    "position_source",
)


class BaseAPI(ABC):
    """Абстрактный класс для работы с API географических сервисов."""

    @abstractmethod
    def get_country_bounding_box(self, country: str) -> tuple[float, float, float, float]:
        """Вернуть координаты страны: юг, север, запад, восток."""

    @abstractmethod
    def get_aeroplanes(self, country: str) -> list[dict[str, Any]]:
        """Вернуть самолёты в воздушном пространстве страны."""


class AeroplanesAPI(BaseAPI):
    """Реализация API: координаты из Nominatim, самолёты из OpenSky."""

    def __init__(self, timeout: float = 10.0) -> None:
        """Запомнить таймаут запросов и подготовить сессию."""
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def get_country_bounding_box(self, country: str) -> tuple[float, float, float, float]:
        """Получить координаты страны через Nominatim.

        Возвращает кортеж (южная, северная, западная, восточная границы).
        Если страна не найдена, выбрасывается ValueError; ошибки сети
        оборачиваются в RuntimeError.
        """
        if not country or not country.strip():
            raise ValueError("Название страны не может быть пустым")

        try:
            params: dict[str, str | int] = {"q": country.strip(), "format": "json", "limit": 1}
            response = self.session.get(
                NOMINATIM_URL,
                params=params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as error:
            raise RuntimeError(f"Не удалось получить координаты страны: {error}") from error
        except ValueError as error:
            raise RuntimeError("Nominatim вернул некорректный JSON") from error

        if not isinstance(payload, list) or not payload:
            raise ValueError(f"Страна не найдена: {country}")

        bounding_box = payload[0].get("boundingbox")
        if not isinstance(bounding_box, list) or len(bounding_box) != 4:
            raise ValueError(f"Для страны {country} не найдены координаты")

        try:
            south, north, west, east = (float(value) for value in bounding_box)
        except (TypeError, ValueError) as error:
            raise ValueError(f"Некорректные координаты страны {country}") from error
        return south, north, west, east

    def get_aeroplanes(self, country: str) -> list[dict[str, Any]]:
        """Получить самолёты в воздушном пространстве страны.

        Координаты страны берутся из Nominatim, затем запрашивается OpenSky.
        Каждый самолёт возвращается словарём с понятными именами полей.
        Пустой ответ API даёт пустой список.
        """
        south, north, west, east = self.get_country_bounding_box(country)

        try:
            response = self.session.get(
                OPENSKY_URL,
                params={"lamin": south, "lamax": north, "lomin": west, "lomax": east},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except requests.RequestException as error:
            raise RuntimeError(f"Не удалось получить данные о самолётах: {error}") from error
        except ValueError as error:
            raise RuntimeError("OpenSky вернул некорректный JSON") from error

        states = payload.get("states") if isinstance(payload, dict) else None
        if not states:
            return []

        aeroplanes: list[dict[str, Any]] = []
        for state in states:
            if not isinstance(state, list) or len(state) < len(STATE_FIELDS):
                continue
            aeroplanes.append(dict(zip(STATE_FIELDS, state)))
        return aeroplanes
