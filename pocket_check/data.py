"""Завантаження подій із таблиці кейсу. Дані кейсу в репозиторій не входять."""
import pandas as pd


def load_events(xlsx_path: str) -> pd.DataFrame:
    """Повертає події з аркуша «Data #1.b» (один рядок = одна подія)."""
    events = pd.read_excel(xlsx_path, sheet_name="Data #1.b")
    events["event_date"] = pd.to_datetime(events["event_date"])
    events["imported_date"] = pd.to_datetime(events["imported_date"])
    return events
