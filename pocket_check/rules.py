"""Правила виявлення проблем у даних.

input:      події користувача та дата as_of
processing: правила без доступу до міток аналітиків (мітка duplicate_transaction не використовується для виявлення)
output:     стан даних, пропозиції і текст для користувача. Якщо дані неповні, суми не стверджуються.
"""
import pandas as pd

WINDOW_DAYS = 14                # вікно для дублів і транзакцій
SYNC_WINDOW_DAYS = 7            # вікно для збоїв синхронізації
SYNC_GAP_DAYS = 2               # затримка імпорту, з якої вважаємо збій
MIN_CATEGORY_FIXES = 3          # скільки однакових виправлень потрібно, щоб узагальнити
CATEGORY_LOOKBACK_DAYS = 90     # виправлення категорій беремо за довшу історію
# У застосунку дубль виглядає як звичайна транзакція, тому обидва типи беремо як транзакції
TX_TYPES = ["transaction", "duplicate_transaction"]


def _in_days(events: pd.DataFrame, as_of: pd.Timestamp, days: int) -> pd.DataFrame:
    start = as_of - pd.Timedelta(days=days - 1)
    return events[(events.event_date >= start) & (events.event_date <= as_of)]


def detect_duplicates(tx: pd.DataFrame) -> pd.DataFrame:
    """Кандидати на дубль: той самий користувач, сума, продавець і дата. Перший рядок лишаємо, решту позначаємо."""
    tx = tx.sort_values(["event_date", "event_id"])
    mask = tx.duplicated(subset=["amount_usd", "merchant", "event_date"], keep="first")
    return tx[mask]


def detect_sync_issue(events_in_window: pd.DataFrame) -> dict:
    """Збій: системна подія sync_failed або імпорт із затримкою SYNC_GAP_DAYS+ днів."""
    failed = events_in_window[events_in_window.event_type == "sync_failed"]
    tx = events_in_window[events_in_window.event_type.isin(TX_TYPES)].dropna(subset=["amount_usd"])
    lag = (tx.imported_date - tx.event_date).dt.days
    return {"sync_failed_events": len(failed), "late_imports": int((lag >= SYNC_GAP_DAYS).sum())}


def detect_category_rules(lookback: pd.DataFrame) -> dict:
    """Узагальнюємо виправлення лише коли їх MIN_CATEGORY_FIXES+ для того самого продавця з однаковою новою категорією."""
    fixes = lookback[lookback.event_type == "category_corrected"]
    counts = fixes.groupby(["merchant", "corrected_category"]).size()
    return {merchant: cat for (merchant, cat), n in counts.items() if n >= MIN_CATEGORY_FIXES}


def run(user_id: str, events: pd.DataFrame, as_of) -> dict:
    as_of = pd.Timestamp(as_of)
    ev = events[events.user_id == user_id]
    win = _in_days(ev, as_of, WINDOW_DAYS)
    tx = win[win.event_type.isin(TX_TYPES)].dropna(subset=["amount_usd"])

    dups = detect_duplicates(tx)
    sync = detect_sync_issue(_in_days(ev, as_of, SYNC_WINDOW_DAYS))
    rules = detect_category_rules(_in_days(ev, as_of, CATEGORY_LOOKBACK_DAYS))
    corrected_ids = set(ev.loc[ev.event_type == "category_corrected", "related_id"].dropna())
    cat_suggestions = [
        {"event_id": r.event_id, "merchant": r.merchant, "system": r.category, "suggest": rules[r.merchant]}
        for r in tx.itertuples()
        if r.merchant in rules and rules[r.merchant] != r.category and r.event_id not in corrected_ids
    ]

    data_issue = bool(len(dups) or sync["sync_failed_events"] or sync["late_imports"] or cat_suggestions)
    messages = []
    if len(dups):
        messages.append(f"Схоже на дубль: {len(dups)} транзакція на ${round(dups.amount_usd.sum(), 2)}. Видалити? (можна відмінити)")
    if sync["sync_failed_events"] or sync["late_imports"]:
        messages.append("Частина транзакцій із банку, ймовірно, ще не надійшла. Суми за період можуть бути неповними.")
    if cat_suggestions:
        messages.append(f"{len(cat_suggestions)} транзакцій можуть мати неправильну категорію. Є пропозиції, зміни за вами.")

    return {
        "user_id": user_id,
        "as_of": str(as_of.date()),
        "tx_in_window": len(tx),
        "data_issue": data_issue,
        "show_spending_claim": not data_issue,  # за неповних даних суми не стверджуємо
        "total_raw_usd": round(tx.amount_usd.sum(), 2),
        "total_clean_usd": round(tx.drop(dups.index).amount_usd.sum(), 2),
        "dup_candidates": list(dups.event_id),
        "sync": sync,
        "category_suggestions": cat_suggestions,
        "messages": messages,
    }
