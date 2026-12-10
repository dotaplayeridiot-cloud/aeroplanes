"""Фильтрация, сортировка и вывод самолётов."""

import re
from typing import Any

from src.models import Aeroplane
from src.storage import BaseSaver

ALTITUDE_RANGE_PATTERN = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*[-–]\s*(-?\d+(?:[.,]\d+)?)\s*$")


def parse_altitude_range(value: str) -> tuple[float, float]:
    """Разобрать диапазон высот вида ``1000 - 15000``.

    Возвращает кортеж (минимум, максимум). При неверном формате
    или перевёрнутых границах выбрасывается ValueError.
    """
    match = ALTITUDE_RANGE_PATTERN.match(value or "")
    if match is None:
        raise ValueError("Диапазон высот указывается в формате «1000 - 15000»")

    minimum = float(match.group(1).replace(",", "."))
    maximum = float(match.group(2).replace(",", "."))
    if minimum > maximum:
        raise ValueError("Минимальная высота больше максимальной")
    return minimum, maximum


def filter_aeroplanes(aeroplanes: list[Aeroplane], countries: list[str]) -> list[Aeroplane]:
    """Оставить самолёты, зарегистрированные в указанных странах.

    Сравнение не зависит от регистра. Пустой список стран означает,
    что фильтрация не нужна и возвращаются все самолёты.
    """
    if not countries:
        return list(aeroplanes)

    wanted = {country.strip().lower() for country in countries if country.strip()}
    if not wanted:
        return list(aeroplanes)
    return [aeroplane for aeroplane in aeroplanes if aeroplane.origin_country.lower() in wanted]


def filter_by_altitude(
    aeroplanes: list[Aeroplane],
    altitude_range: tuple[float, float],
) -> list[Aeroplane]:
    """Оставить самолёты, высота которых входит в диапазон включительно."""
    minimum, maximum = altitude_range
    return [aeroplane for aeroplane in aeroplanes if minimum <= aeroplane.altitude <= maximum]


def sort_aeroplanes(aeroplanes: list[Aeroplane], reverse: bool = True) -> list[Aeroplane]:
    """Отсортировать самолёты по высоте, затем по скорости.

    По умолчанию порядок убывающий — самые высокие самолёты первыми.
    """
    return sorted(aeroplanes, key=lambda aeroplane: (aeroplane.altitude, aeroplane.velocity), reverse=reverse)


def get_top_aeroplanes(aeroplanes: list[Aeroplane], limit: int) -> list[Aeroplane]:
    """Вернуть первые ``limit`` самолётов из отсортированного списка."""
    if limit <= 0:
        raise ValueError("Количество самолётов для вывода должно быть положительным")
    return list(aeroplanes[:limit])


def save_aeroplanes(aeroplanes: list[Aeroplane], saver: BaseSaver) -> None:
    """Сохранить самолёты в хранилище через абстрактный интерфейс."""
    for aeroplane in aeroplanes:
        saver.add_aeroplane(aeroplane)


def format_aeroplanes(aeroplanes: list[Aeroplane]) -> str:
    """Сформировать человекочитаемый список самолётов."""
    if not aeroplanes:
        return "Самолёты не найдены"
    lines = [f"Найдено самолётов: {len(aeroplanes)}"]
    for index, aeroplane in enumerate(aeroplanes, start=1):
        lines.append(f"{index}. {aeroplane}")
    return "\n".join(lines)


def describe_error(error: Exception) -> str:
    """Вернуть текст ошибки для вывода пользователю."""
    return f"Ошибка: {error}"


def safe_call(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Вызвать функцию и вернуть None при ошибке, записав причину в лог."""
    try:
        return func(*args, **kwargs)
    except (ValueError, RuntimeError) as error:
        print(describe_error(error))
        return None
