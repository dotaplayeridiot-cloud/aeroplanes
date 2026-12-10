"""Хранение информации о самолётах: абстрактный класс и JSON-хранилище."""

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from src.models import Aeroplane

BASE_DIR = Path(__file__).resolve().parents[1]
DEFAULT_PATH = BASE_DIR / "data" / "aeroplanes.json"


class BaseSaver(ABC):
    """Абстрактный класс хранилища информации о самолётах."""

    @abstractmethod
    def add_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Добавить самолёт в хранилище."""

    @abstractmethod
    def get_aeroplanes(self, **criteria: Any) -> list[Aeroplane]:
        """Получить самолёты из хранилища по указанным критериям."""

    @abstractmethod
    def delete_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Удалить самолёт из хранилища."""


class JSONSaver(BaseSaver):
    """Хранилище самолётов в JSON-файле."""

    def __init__(self, file_path: str | Path | None = None) -> None:
        """Запомнить путь к файлу и создать папку при необходимости."""
        self.file_path = Path(file_path) if file_path is not None else DEFAULT_PATH
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> list[dict[str, Any]]:
        """Прочитать список самолётов из файла.

        Отсутствующий или повреждённый файл считается пустым хранилищем.
        """
        if not self.file_path.exists():
            return []
        try:
            with open(self.file_path, encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError):
            return []
        if not isinstance(data, list):
            return []
        return [item for item in data if isinstance(item, dict)]

    def _write(self, data: list[dict[str, Any]]) -> None:
        """Записать список самолётов в файл в UTF-8."""
        with open(self.file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    def add_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Добавить самолёт в JSON-файл."""
        data = self._read()
        data.append(aeroplane.to_dict())
        self._write(data)

    def get_aeroplanes(self, **criteria: Any) -> list[Aeroplane]:
        """Вернуть самолёты, у которых поля совпадают с критериями.

        Например, ``get_aeroplanes(origin_country="Spain")``. Без критериев
        возвращаются все сохранённые самолёты.
        """
        result: list[Aeroplane] = []
        for item in self._read():
            if any(item.get(key) != value for key, value in criteria.items()):
                continue
            try:
                result.append(Aeroplane(**item))
            except (TypeError, ValueError):
                continue
        return result

    def delete_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Удалить самолёт из файла по позывному и стране регистрации."""
        data = self._read()
        filtered = [
            item
            for item in data
            if not (
                item.get("callsign") == aeroplane.callsign
                and item.get("origin_country") == aeroplane.origin_country
            )
        ]
        self._write(filtered)
