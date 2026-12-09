"""Тест-кейси на реальних даних кейсу. Запуск: CASE_XLSX=/шлях/до/таблиці.xlsx pytest
Без змінної CASE_XLSX тести пропускаються, бо дані кейсу в репозиторій не входять."""
import os

import pytest

from pocket_check import rules
from pocket_check.data import load_events

XLSX = os.environ.get("CASE_XLSX")
pytestmark = pytest.mark.skipif(not XLSX, reason="потрібен шлях до таблиці кейсу (CASE_XLSX)")


@pytest.fixture(scope="module")
def events():
    return load_events(XLSX)


def test_clean_user_shows_spending(events):
    r = rules.run("U0002", events, "2026-09-01")
    assert r["data_issue"] is False
    assert r["show_spending_claim"] is True


def test_duplicate_is_flagged_not_removed(events):
    r = rules.run("U0008", events, "2026-07-04")
    assert r["dup_candidates"] == ["E00100"]
    assert r["show_spending_claim"] is False


def test_sync_failure_hides_spending(events):
    r = rules.run("U0001", events, "2026-09-01")
    assert r["sync"]["sync_failed_events"] >= 1
    assert r["show_spending_claim"] is False


def test_single_category_fix_is_not_generalized(events):
    r = rules.run("U0005", events, "2026-08-20")
    assert r["category_suggestions"] == []


def test_duplicate_plus_sync_on_incomplete_data(events):
    r = rules.run("U0006", events, "2026-09-01")
    assert "E00080" in r["dup_candidates"]
    assert r["sync"]["sync_failed_events"] >= 1
    assert r["show_spending_claim"] is False
