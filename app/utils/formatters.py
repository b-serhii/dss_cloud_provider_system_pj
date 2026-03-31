from __future__ import annotations

from rich.table import Table


def build_table(title: str, columns: list[str], rows: list[list[str]]) -> Table:
    table = Table(title=title)
    for column in columns:
        table.add_column(column)
    for row in rows:
        table.add_row(*[str(cell) for cell in row])
    return table



def bar(value: float, scale: int = 20) -> str:
    filled = max(0, min(scale, round(value * scale)))
    return "█" * filled + "░" * (scale - filled)
