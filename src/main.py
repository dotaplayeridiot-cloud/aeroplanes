"""Консольная программа работы с самолётами."""

from src.api import AeroplanesAPI, BaseAPI
from src.models import Aeroplane
from src.storage import BaseSaver, JSONSaver
from src.utils import (
    filter_aeroplanes,
    filter_by_altitude,
    format_aeroplanes,
    get_top_aeroplanes,
    parse_altitude_range,
    save_aeroplanes,
    sort_aeroplanes,
)


def _ask_top_n() -> int | None:
    """Запросить количество самолётов для вывода."""
    raw = input("Введите количество самолётов для вывода в топ N: ").strip()
    try:
        value = int(raw)
    except ValueError:
        print("Ошибка: количество должно быть целым числом")
        return None
    if value <= 0:
        print("Ошибка: количество должно быть положительным")
        return None
    return value


def _ask_altitude_range() -> tuple[float, float] | None:
    """Запросить диапазон высот; пустая строка означает «без фильтра»."""
    raw = input("Введите диапазон высот полёта (пример: 1000 - 12000) или Enter: ").strip()
    if not raw:
        return None
    try:
        return parse_altitude_range(raw)
    except ValueError as error:
        print(f"Ошибка: {error}")
        return None


def user_interaction(api: BaseAPI | None = None, saver: BaseSaver | None = None) -> None:
    """Запросить у пользователя страну и параметры выборки, показать самолёты.

    Данные о самолётах сохраняются в JSON-файл, а отфильтрованный и
    отсортированный список выводится в консоль.
    """
    api = api or AeroplanesAPI()
    saver = saver or JSONSaver()

    country = input("Введите название страны: ").strip()
    if not country:
        print("Ошибка: название страны не может быть пустым")
        return

    try:
        raw_aeroplanes = api.get_aeroplanes(country)
    except (RuntimeError, ValueError) as error:
        print(f"Ошибка: {error}")
        return

    aeroplanes = Aeroplane.cast_to_object_list(raw_aeroplanes)
    if not aeroplanes:
        print("В воздушном пространстве страны самолёты не найдены")
        return

    save_aeroplanes(aeroplanes, saver)

    top_n = _ask_top_n()
    if top_n is None:
        return

    countries = input("Введите страны регистрации для фильтрации через запятую или Enter: ").split(",")
    altitude_range = _ask_altitude_range()

    selected = filter_aeroplanes(aeroplanes, countries)
    if altitude_range is not None:
        selected = filter_by_altitude(selected, altitude_range)

    sorted_aeroplanes = sort_aeroplanes(selected)
    top_aeroplanes = get_top_aeroplanes(sorted_aeroplanes, top_n)
    print(format_aeroplanes(top_aeroplanes))


def main() -> None:
    """Точка входа программы."""
    user_interaction()


if __name__ == "__main__":
    main()
