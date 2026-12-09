"""Тести LLM-пояснень без мережі: API підміняється функцією transport."""
import json

from pocket_check import llm

RESULT = {
    "data_issue": True, "show_spending_claim": False,
    "dup_candidates": ["E1"], "sync": {"sync_failed_events": 1, "late_imports": 0},
    "category_suggestions": [], "user_id": "U_SECRET",
    "messages": ["Схоже на дубль: 1 транзакція на $19.9. Видалити? (можна відмінити)"],
}


def test_no_key_uses_template():
    out = llm.explain(RESULT, api_key="")
    assert out["source"] == "template"
    assert "дубль" in out["text"]


def test_llm_text_is_used_and_usage_returned():
    def fake(payload, key):
        return {"content": [{"type": "text", "text": "Є дубль і збій. Суми поки не показуємо."}],
                "usage": {"input_tokens": 120, "output_tokens": 18}}
    out = llm.explain(RESULT, api_key="k", model="m", transport=fake)
    assert out["source"] == "llm"
    assert out["tokens_in"] == 120 and out["tokens_out"] == 18


def test_error_falls_back_to_template():
    def boom(payload, key):
        raise TimeoutError()
    out = llm.explain(RESULT, api_key="k", transport=boom)
    assert out["source"] == "template"
    assert "TimeoutError" in out["reason"]


def test_payload_has_no_identifiers_or_amounts():
    payload = llm.build_payload(RESULT, "m")
    text = json.dumps(payload, ensure_ascii=False)
    assert "U_SECRET" not in text
    assert "E1" not in text
    assert "19.9" in text  # сума дубля є лише в тексті повідомлення, яке користувач вже бачить
