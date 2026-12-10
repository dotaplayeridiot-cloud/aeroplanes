"""Проверки фильтрации, сортировки и вывода самолётов."""

from typing import Any

import pytest

from src.models import Aeroplane
from src.storage import BaseSaver
from src.utils import (
    describe_error,
    filter_aeroplanes,
    filter_by_altitude,
    format_aeroplanes,
    get_top_aeroplanes,
    parse_altitude_range,
    safe_call,
    save_aeroplanes,
    sort_aeroplanes,
)


class MemorySaver(BaseSaver):
    """Простое хранилище в памяти для проверки save_aeroplanes."""

    def __init__(self) -> None:
        """Создать пустое хранилище."""
        self.items: list[Aeroplane] = []

    def add_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Добавить самолёт в список."""
        self.items.append(aeroplane)

    def get_aeroplanes(self, **criteria: Any) -> list[Aeroplane]:
        """Вернуть все сохранённые самолёты."""
        return list(self.items)

    def delete_aeroplane(self, aeroplane: Aeroplane) -> None:
        """Удалить самолёт из списка."""
        if aeroplane in self.items:
            self.items.remove(aeroplane)


@pytest.fixture
def aeroplanes() -> list[Aeroplane]:
    """Три самолёта разных стран и высот."""
    return [
        Aeroplane("UAL1", "United States", 250.0, 10000.0),
        Aeroplane("IBE2", "Spain", 200.0, 8000.0),
        Aeroplane("AEA3", "Spain", 150.0, 12000.0),
    ]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("1000 - 12000", (1000.0, 12000.0)),
        ("1000-12000", (1000.0, 12000.0)),
        (" 1000,5 – 2000,5 ", (1000.5, 2000.5)),
        ("0 - 0", (0.0, 0.0)),
    ],
)
def test_parse_altitude_range(value: str, expected: tuple[float, float]) -> None:
    """Диапазон высот принимается в разных форматах записи."""
    assert parse_altitude_range(value) == expected


@pytest.mark.parametrize("value", ["", "1000", "1000 -", "abc", "1000 - abc"])
def test_parse_altitude_range_invalid(value: str) -> None:
    """Неверный формат диапазона вызывает ValueError."""
    with pytest.raises(ValueError, match="формате"):
        parse_altitude_range(value)


def test_parse_altitude_range_reversed() -> None:
    """Перевёрнутые границы вызывают ValueError."""
    with pytest.raises(ValueError, match="больше максимальной"):
        parse_altitude_range("5000 - 1000")


def test_filter_aeroplanes(aeroplanes: list[Aeroplane]) -> None:
    """Фильтр по странам не зависит от регистра."""
    assert [item.callsign for item in filter_aeroplanes(aeroplanes, ["spain"])] == ["IBE2", "AEA3"]
    assert [item.callsign for item in filter_aeroplanes(aeroplanes, ["SPAIN", " united states "])] == [
        "UAL1",
        "IBE2",
        "AEA3",
    ]


def test_filter_aeroplanes_empty_list(aeroplanes: list[Aeroplane]) -> None:
    """Пустой список стран означает отсутствие фильтрации."""
    assert filter_aeroplanes(aeroplanes, []) == aeroplanes
    assert filter_aeroplanes(aeroplanes, ["   "]) == aeroplanes


def test_filter_by_altitude(aeroplanes: list[Aeroplane]) -> None:
    """Фильтр по высоте включает границы диапазона."""
    selected = filter_by_altitude(aeroplanes, (8000.0, 10000.0))

    assert [item.callsign for item in selected] == ["UAL1", "IBE2"]


def test_sort_aeroplanes(aeroplanes: list[Aeroplane]) -> None:
    """По умолчанию самолёты сортируются по высоте по убыванию."""
    assert [item.callsign for item in sort_aeroplanes(aeroplanes)] == ["AEA3", "UAL1", "IBE2"]
    assert [item.callsign for item in sort_aeroplanes(aeroplanes, reverse=False)] == ["IBE2", "UAL1", "AEA3"]


def test_get_top_aeroplanes(aeroplanes: list[Aeroplane]) -> None:
    """Топ-N берёт первые элементы отсортированного списка."""
    top = get_top_aeroplanes(sort_aeroplanes(aeroplanes), 2)

    assert [item.callsign for item in top] == ["AEA3", "UAL1"]


def test_get_top_aeroplanes_more_than_exists(aeroplanes: list[Aeroplane]) -> None:
    """Если N больше списка, возвращаются все самолёты."""
    assert len(get_top_aeroplanes(aeroplanes, 10)) == 3


@pytest.mark.parametrize("limit", [0, -1])
def test_get_top_aeroplanes_invalid(limit: int) -> None:
    """Неположительное N вызывает ValueError."""
    with pytest.raises(ValueError, match="положительным"):
        get_top_aeroplanes([], limit)


def test_save_aeroplanes(aeroplanes: list[Aeroplane]) -> None:
    """Сохранение идёт через абстрактный интерфейс хранилища."""
    saver = MemorySaver()

    save_aeroplanes(aeroplanes, saver)

    assert len(saver.items) == 3


def test_format_aeroplanes(aeroplanes: list[Aeroplane]) -> None:
    """Вывод содержит количество и строки самолётов."""
    text = format_aeroplanes(aeroplanes)

    assert "Найдено самолётов: 3" in text
    assert "1. UAL1 (United States)" in text


def test_format_aeroplanes_empty() -> None:
    """Пустой список выводится отдельным сообщением."""
    assert format_aeroplanes([]) == "Самолёты не найдены"


def test_describe_error() -> None:
    """Текст ошибки содержит исходное сообщение."""
    assert describe_error(ValueError("сбой")) == "Ошибка: сбой"


def test_safe_call_success() -> None:
    """Успешный вызов возвращает результат."""
    assert safe_call(lambda value: value * 2, 3) == 6


def test_safe_call_error(capsys: pytest.CaptureFixture[str]) -> None:
    """Ошибка печатается и превращается в None."""
    assert safe_call(lambda: int("abc")) is None
    assert "Ошибка" in capsys.readouterr().out
