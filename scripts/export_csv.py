"""Експорт таблиць кейсу у CSV. Результат іде в папку data/, яка не потрапляє в репозиторій.

Запуск:  python3 scripts/export_csv.py "/шлях/до/IT School 2027 __ Case Task.xlsx"
"""
import csv
import os
import sys

import pandas as pd

SHEETS = {"Data #1.a": "users.csv", "Data #1.b": "events.csv", "Data #1.c": "insights.csv"}


def main(xlsx_path: str, out_dir: str = "data") -> None:
    os.makedirs(out_dir, exist_ok=True)
    for sheet, name in SHEETS.items():
        df = pd.read_excel(xlsx_path, sheet_name=sheet)
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime("%Y-%m-%d")
        path = os.path.join(out_dir, name)
        df.to_csv(path, index=False, quoting=csv.QUOTE_MINIMAL, na_rep="")
        print(f"{sheet} -> {path} ({len(df)} рядків)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Вкажіть шлях до xlsx")
    main(sys.argv[1])
