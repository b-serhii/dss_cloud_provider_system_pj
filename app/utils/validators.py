from __future__ import annotations


def validate_criterion_type(raw: str) -> str:
    value = raw.strip().lower()
    if value not in {"maximize", "minimize"}:
        raise ValueError("Тип критерію має бути maximize або minimize.")
    return value


def validate_positive_float(raw: str) -> float:
    try:
        value = float(raw.strip().replace(",", "."))
    except ValueError as exc:
        raise ValueError("Потрібно ввести число.") from exc
    if value < 0:
        raise ValueError("Число не може бути від'ємним.")
    return value


def validate_non_empty(raw: str, field_name: str) -> str:
    value = raw.strip()
    if not value:
        raise ValueError(f"Поле '{field_name}' не може бути порожнім.")
    return value
