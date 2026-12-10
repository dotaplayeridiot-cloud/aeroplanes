"""Проверки JSON-хранилища самолётов."""

import json
from pathlib import Path

import pytest

from src.models import Aeroplane
from src.storage import JSONSaver


@pytest.fixture
def saver(tmp_path: Path) -> JSONSaver:
    """Хранилище во временном файле."""
    return JSONSaver(tmp_path / "aeroplanes.json")


def test_add_and_get(saver: JSONSaver) -> None:
    """Добавленный самолёт читается обратно как объект."""
    saver.add_aeroplane(Aeroplane("UAL1", "United States", 250.0, 10000.0))

    saved = saver.get_aeroplanes()

    assert len(saved) == 1
    assert saved[0].callsign == "UAL1"
    assert saved[0].altitude == 10000.0


def test_add_several(saver: JSONSaver) -> None:
    """Файл накапливает несколько самолётов."""
    saver.add_aeroplane(Aeroplane("UAL1", "United States", 250.0, 10000.0))
    saver.add_aeroplane(Aeroplane("IBE2", "Spain", 200.0, 8000.0))

    assert len(saver.get_aeroplanes()) == 2


def test_get_by_criteria(saver: JSONSaver) -> None:
    """Выборка по стране регистрации возвращает только нужные самолёты."""
    saver.add_aeroplane(Aeroplane("UAL1", "United States", 250.0, 10000.0))
    saver.add_aeroplane(Aeroplane("IBE2", "Spain", 200.0, 8000.0))

    spanish = saver.get_aeroplanes(origin_country="Spain")

    assert len(spanish) == 1
    assert spanish[0].callsign == "IBE2"


def test_get_with_unknown_criteria(saver: JSONSaver) -> None:
    """Неизвестный критерий не даёт совпадений."""
    saver.add_aeroplane(Aeroplane("UAL1", "United States", 250.0, 10000.0))

    assert saver.get_aeroplanes(unknown="value") == []


def test_delete_aeroplane(saver: JSONSaver) -> None:
    """Удаление убирает самолёт по позывному и стране."""
    first = Aeroplane("UAL1", "United States", 250.0, 10000.0)
    second = Aeroplane("IBE2", "Spain", 200.0, 8000.0)
    saver.add_aeroplane(first)
    saver.add_aeroplane(second)

    saver.delete_aeroplane(first)

    remaining = saver.get_aeroplanes()
    assert len(remaining) == 1
    assert remaining[0].callsign == "IBE2"


def test_delete_missing_aeroplane_keeps_data(saver: JSONSaver) -> None:
    """Удаление отсутствующего самолёта не портит файл."""
    saver.add_aeroplane(Aeroplane("UAL1", "United States", 250.0, 10000.0))

    saver.delete_aeroplane(Aeroplane("NONE", "Spain", 100.0, 1000.0))

    assert len(saver.get_aeroplanes()) == 1


def test_missing_file_returns_empty(saver: JSONSaver) -> None:
    """Отсутствующий файл считается пустым хранилищем."""
    assert saver.get_aeroplanes() == []


def test_corrupted_file_returns_empty(saver: JSONSaver) -> None:
    """Повреждённый JSON не роняет программу."""
    saver.file_path.write_text("{broken", encoding="utf-8")

    assert saver.get_aeroplanes() == []


def test_non_list_json_returns_empty(saver: JSONSaver) -> None:
    """JSON с корневым объектом вместо списка игнорируется."""
    saver.file_path.write_text(json.dumps({"callsign": "UAL1"}), encoding="utf-8")

    assert saver.get_aeroplanes() == []


def test_invalid_records_are_skipped(saver: JSONSaver) -> None:
    """Некорректные записи внутри файла не мешают читать корректные."""
    saver.file_path.write_text(
        json.dumps(
            [
                {"callsign": "UAL1", "origin_country": "United States", "velocity": 250.0, "altitude": 10000.0},
                {"callsign": "", "origin_country": "Spain", "velocity": 100.0, "altitude": 1000.0},
                "not a dict",
            ]
        ),
        encoding="utf-8",
    )

    saved = saver.get_aeroplanes()

    assert len(saved) == 1
    assert saved[0].callsign == "UAL1"
