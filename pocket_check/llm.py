"""Пояснення результату правил текстом через LLM (Claude Lite).

input:      результат rules.run() і необов'язковий ключ API з середовища ANTHROPIC_API_KEY
processing: у модель надходять лише агреговані ознаки (лічильники, прапорці, тексти повідомлень).
            Ідентифікатори користувачів, суми окремих транзакцій і назви продавців не передаються.
            Єдине виключення: текст повідомлення вже містить суму дубля, яку користувач бачить в інтерфейсі.
output:     dict з текстом, джерелом ("llm" або "template") і використанням токенів.
Без ключа або за помилки API повертається шаблонний текст із rules.py, тож застосунок не падає.
"""
import json
import os
import urllib.error
import urllib.request

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
DEFAULT_MODEL = "claude-haiku-5-5"   # Lite з умови кейсу; модель можна змінити через POCKET_LLM_MODEL
MAX_TOKENS = 200                     # ліміт на відповідь, відповідає припущенню 200 вихідних токенів
TIMEOUT_S = 20

SYSTEM = (
    "Ти пояснюєш користувачеві застосунку для обліку витрат стан його даних. "
    "Пиши українською, коротко (до 3 речень), без вигадок і без обіцянок. "
    "Якщо дані неповні, прямо скажи, що суми можуть бути неточними, і не називай суму витрат."
)


def build_payload(result: dict, model: str) -> dict:
    """Лише агреговані поля. user_id, суми окремих транзакцій і продавці сюди не потрапляють."""
    facts = {
        "data_issue": result["data_issue"],
        "show_spending_claim": result["show_spending_claim"],
        "duplicate_candidates": len(result["dup_candidates"]),
        "sync_failed_events": result["sync"]["sync_failed_events"],
        "late_imports": result["sync"]["late_imports"],
        "category_suggestions": len(result["category_suggestions"]),
        "messages": result["messages"],
    }
    return {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM,
        "messages": [{"role": "user", "content": "Ознаки:\n" + json.dumps(facts, ensure_ascii=False)}],
    }


def _post(payload: dict, api_key: str) -> dict:
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-api-key": api_key, "anthropic-version": API_VERSION, "content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
        return json.loads(resp.read().decode("utf-8"))


def template_text(result: dict) -> str:
    return " ".join(result["messages"]) if result["messages"] else "Дані виглядають повними. Суми можна показати."


def explain(result: dict, api_key: str = None, model: str = None, transport=None) -> dict:
    """transport(payload, api_key) -> відповідь API; підміняється в тестах."""
    api_key = api_key if api_key is not None else os.environ.get("ANTHROPIC_API_KEY", "")
    model = model or os.environ.get("POCKET_LLM_MODEL", DEFAULT_MODEL)
    if not api_key:
        return {"text": template_text(result), "source": "template", "reason": "немає ANTHROPIC_API_KEY"}
    transport = transport or _post
    try:
        resp = transport(build_payload(result, model), api_key)
        text = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text").strip()
        if not text:
            raise ValueError("порожня відповідь")
        usage = resp.get("usage", {})
        return {"text": text, "source": "llm", "model": model,
                "tokens_in": usage.get("input_tokens"), "tokens_out": usage.get("output_tokens")}
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        return {"text": template_text(result), "source": "template", "reason": f"помилка LLM: {type(e).__name__}"}
