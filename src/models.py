"""Модель самолёта с валидацией и сравнением по скорости и высоте."""

from typing import Any


class Aeroplane:
    """Самолёт в воздушном пространстве страны.

    Атрибуты: позывной, страна регистрации, скорость (м/с), высота (м),
    долгота и широта. Сравнение самолётов выполняется по паре
    «скорость, высота»: сначала сравнивается скорость, затем высота.
    """

    callsign: str
    origin_country: str
    velocity: float
    altitude: float
    longitude: float
    latitude: float

    def __init__(
        self,
        callsign: str,
        origin_country: str,
        velocity: float,
        altitude: float,
        longitude: float = 0.0,
        latitude: float = 0.0,
    ) -> None:
        """Создать самолёт и проверить корректность переданных данных."""
        self.callsign = self._validate_text(callsign, "Позывной")
        self.origin_country = self._validate_text(origin_country, "Страна регистрации")
        self.velocity = self._validate_number(velocity, "Скорость")
        self.altitude = self._validate_number(altitude, "Высота")
        self.longitude = self._validate_number(longitude, "Долгота", allow_negative=True)
        self.latitude = self._validate_number(latitude, "Широта", allow_negative=True)

    @staticmethod
    def _validate_text(value: Any, field: str) -> str:
        """Проверить, что значение — непустая строка."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} должен быть непустой строкой")
        return value.strip()

    @staticmethod
    def _validate_number(value: Any, field: str, allow_negative: bool = False) -> float:
        """Проверить, что значение — число в допустимом диапазоне."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} должен быть числом")
        number = float(value)
        if number != number or number in (float("inf"), float("-inf")):
            raise ValueError(f"{field} должен быть конечным числом")
        if not allow_negative and number < 0:
            raise ValueError(f"{field} не может быть отрицательным")
        return number

    @classmethod
    def cast_to_object_list(cls, aeroplanes: list[dict[str, Any]]) -> list["Aeroplane"]:
        """Преобразовать список словарей API в список объектов Aeroplane.

        Записи с отсутствующими или некорректными данными пропускаются.
        """
        objects: list[Aeroplane] = []
        for aeroplane in aeroplanes:
            try:
                objects.append(cls.from_api(aeroplane))
            except (ValueError, KeyError, TypeError):
                continue
        return objects

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "Aeroplane":
        """Создать самолёт из записи API OpenSky."""
        callsign = data.get("callsign")
        if not isinstance(callsign, str) or not callsign.strip():
            raise ValueError("У самолёта нет позывного")
        return cls(
            callsign=callsign,
            origin_country=str(data.get("origin_country", "")),
            velocity=float(data["velocity"]),
            altitude=float(data["baro_altitude"]),
            longitude=float(data.get("longitude") or 0.0),
            latitude=float(data.get("latitude") or 0.0),
        )

    def to_dict(self) -> dict[str, Any]:
        """Вернуть самолёт в виде словаря для сохранения в файл."""
        return {
            "callsign": self.callsign,
            "origin_country": self.origin_country,
            "velocity": self.velocity,
            "altitude": self.altitude,
            "longitude": self.longitude,
            "latitude": self.latitude,
        }

    def _comparison_key(self) -> tuple[float, float]:
        """Ключ сравнения: скорость, затем высота."""
        return self.velocity, self.altitude

    def __eq__(self, other: object) -> bool:
        """Самолёты равны, если совпадают позывной, страна, скорость и высота."""
        if not isinstance(other, Aeroplane):
            return NotImplemented
        return (
            self.callsign == other.callsign
            and self.origin_country == other.origin_country
            and self._comparison_key() == other._comparison_key()
        )

    def __hash__(self) -> int:
        """Хеш по тем же полям, что и равенство: самолёты можно хранить в множествах."""
        return hash((self.callsign, self.origin_country, self.velocity, self.altitude))

    def __lt__(self, other: "Aeroplane") -> bool:
        """Сравнить самолёты по скорости, затем по высоте."""
        if not isinstance(other, Aeroplane):
            return NotImplemented
        return self._comparison_key() < other._comparison_key()

    def __le__(self, other: "Aeroplane") -> bool:
        """Сравнить самолёты по скорости, затем по высоте (не строго)."""
        if not isinstance(other, Aeroplane):
            return NotImplemented
        return self._comparison_key() <= other._comparison_key()

    def __gt__(self, other: "Aeroplane") -> bool:
        """Сравнить самолёты по скорости, затем по высоте."""
        if not isinstance(other, Aeroplane):
            return NotImplemented
        return self._comparison_key() > other._comparison_key()

    def __ge__(self, other: "Aeroplane") -> bool:
        """Сравнить самолёты по скорости, затем по высоте (не строго)."""
        if not isinstance(other, Aeroplane):
            return NotImplemented
        return self._comparison_key() >= other._comparison_key()

    def __repr__(self) -> str:
        """Вернуть читаемое представление самолёта."""
        return (
            f"Aeroplane(callsign={self.callsign!r}, country={self.origin_country!r}, "
            f"velocity={self.velocity}, altitude={self.altitude})"
        )

    def __str__(self) -> str:
        """Вернуть строку для вывода пользователю."""
        return (
            f"{self.callsign} ({self.origin_country}): "
            f"скорость {self.velocity:.1f} м/с, высота {self.altitude:.0f} м"
        )
