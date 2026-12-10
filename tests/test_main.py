"""Проверки консольного взаимодействия с пользователем."""

from typing import Any

import pytest

from src.api import BaseAPI
from src.main import user_interaction
from src.models import Aeroplane
from src.storage import BaseSaver

PLANES: list[dict[str, Any]] = [
    {
        "callsign": "UAL1",
        "origin_country": "United States",
        "velocity": 250.0,
        "baro_altitude": 10000.0,
        "longitude": 1.0,
        "latitude": 2.0,
    },
    {
        "callsign": "IBE2",
        "origin_country": "Spain",
        "velocity": 200.0,
        "baro_altitude": 8000.0,
        "longitude": 1.0,
        "latitude": 2.0,
    },
    {
        "callsign": "AEA3",
        "origin_country": "Spain",
        "velocity": 150.0,
        "baro_altitude": 12000.0,
        "longitude": 1.0,
        "latitude": 2.0,
    },
]


class FakeAPI(BaseAPI):
    """API-заглушка, отдающая заранее заданные данные."""

    def __init__(self, payload: list[dict[str, Any]] | None = None, error: Exception | None = None) -> None:
        """Запомнить данные и возможную ошибку."""
        self.payload = payload or []
        self.error = error

    def get_country_bounding_box(self, country: str) -> tuple[float, float, float, float]:
        """Вернуть фиксированные координаты."""
        return 0.0, 1.0, 0.0, 1.0

    def get_aeroplanes(self, country: str) -> list[dict[str, Any]]:
        """Вернуть данные или выбросить заданную ошибку."""
        if self.error is not None:
            raise self.error
        return self.payload


class MemorySaver(BaseSaver):
    """Хранилище в памяти для проверки сохранения."""

    def __init__(self) -> None:
        """Создать пустое хранилище."""
        self.items: list[Aeroplane] = []

    def add_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Добавить самолёт."""
        self.items.append(aeroplane)

    def get_aeroplanes(self, **criteria: Any) -> list[Aeroplane]:
        """Вернуть сохранённые самолёты."""
        return list(self.items)

    def delete_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Удалить самолёт."""
        if aeroplane in self.items:
            self.items.remove(aeroplane)


def set_input(monkeypatch: pytest.MonkeyPatch, answers: list[str]) -> None:
    """Подменить последовательные ответы пользователя."""
    iterator = iter(answers)
    monkeypatch.setattr("builtins.input", lambda *args: next(iterator))


def test_full_scenario(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Полный сценарий: страна, топ-N, фильтр по стране и высоте."""
    saver = MemorySaver()
    set_input(monkeypatch, ["Spain", "2", "Spain", "1000 - 12000"])

    user_interaction(api=FakeAPI(PLANES), saver=saver)

    output = capsys.readouterr().out
    assert "Найдено самолётов: 2" in output
    assert "AEA3" in output
    assert len(saver.items) == 3


def test_without_filters(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Пустые фильтры пропускают все самолёты."""
    set_input(monkeypatch, ["Spain", "5", "", ""])

    user_interaction(api=FakeAPI(PLANES), saver=MemorySaver())

    assert "Найдено самолётов: 3" in capsys.readouterr().out


def test_empty_country(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Пустое название страны завершает работу с сообщением."""
    set_input(monkeypatch, ["   "])

    user_interaction(api=FakeAPI(PLANES), saver=MemorySaver())

    assert "не может быть пустым" in capsys.readouterr().out


def test_api_error(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Ошибка API печатается, программа не падает."""
    set_input(monkeypatch, ["Spain"])

    user_interaction(api=FakeAPI(error=RuntimeError("нет сети")), saver=MemorySaver())

    assert "Ошибка: нет сети" in capsys.readouterr().out


def test_no_aeroplanes(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Пустой ответ API выводит сообщение."""
    set_input(monkeypatch, ["Spain"])

    user_interaction(api=FakeAPI([]), saver=MemorySaver())

    assert "самолёты не найдены" in capsys.readouterr().out


@pytest.mark.parametrize("answer, expected", [("abc", "целым числом"), ("0", "положительным")])
def test_invalid_top_n(
    answer: str,
    expected: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Некорректное количество самолётов обрабатывается сообщением."""
    set_input(monkeypatch, ["Spain", answer])

    user_interaction(api=FakeAPI(PLANES), saver=MemorySaver())

    assert expected in capsys.readouterr().out


def test_invalid_altitude_range(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Неверный диапазон высот не мешает вывести самолёты."""
    set_input(monkeypatch, ["Spain", "3", "", "abc"])

    user_interaction(api=FakeAPI(PLANES), saver=MemorySaver())

    output = capsys.readouterr().out
    assert "формате" in output
    assert "Найдено самолётов: 3" in output
