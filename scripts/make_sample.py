"""Створює СИНТЕТИЧНІ приклади CSV для веб-застосунку. Це не дані кейсу.

Запуск:  python3 scripts/make_sample.py [seed] [папка]
"""
import csv
import os
import random
import sys
from datetime import date, timedelta

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
out = sys.argv[2] if len(sys.argv) > 2 else "web/samples"
rnd = random.Random(seed)
os.makedirs(out, exist_ok=True)
N = 60
merchants = [("Lidl", "Groceries"), ("Shell", "Transport"), ("Bistro", "Dining"), ("Amazon", "Shopping"), ("Netflix", "Bills")]
start = date(2026, 7, 1)
users, events, insights = [], [], []
eid = 1
for i in range(1, N + 1):
    uid = f"S{i:03d}"
    signup = start + timedelta(days=rnd.randint(0, 40))
    bank = rnd.random() < 0.7
    paid = rnd.random() < 0.85
    pay_date = signup + timedelta(days=7)
    renew = rnd.random() < 0.7
    renewal_date = pay_date + timedelta(days=30)
    users.append({
        "user_id": uid, "signup_date": signup.isoformat(), "country": rnd.choice(["PL", "DE", "ES", "UK"]),
        "onboarding_goal": rnd.choice(["saving", "budgeting"]), "bank_connected": int(bank),
        "initial_payment": "paid" if paid else "failed",
        "initial_payment_date": pay_date.isoformat() if paid else "",
        "first_renewal": ("paid" if renew else "cancelled") if paid else "not_eligible",
        "renewal_date": renewal_date.isoformat() if paid else "",
        "cancel_date": "" if renew or not paid else (pay_date + timedelta(days=20)).isoformat(),
        "cancel_reason": "" if renew or not paid else rnd.choice(["price", "missing_transactions", "no_answer"]),
    })
    if not paid:
        continue
    for _ in range(rnd.randint(3, 10)):
        d = pay_date + timedelta(days=rnd.randint(0, 29))
        m, c = rnd.choice(merchants)
        amt = round(rnd.uniform(5, 80), 2)
        events.append({"event_id": f"E{eid:05d}", "user_id": uid, "event_date": d.isoformat(), "event_type": "transaction",
                       "amount_usd": amt, "merchant": m, "category": c, "imported_date": d.isoformat()})
        eid += 1
        if rnd.random() < 0.06:
            events.append({"event_id": f"E{eid:05d}", "user_id": uid, "event_date": d.isoformat(), "event_type": "duplicate_transaction",
                           "amount_usd": amt, "merchant": m, "category": c, "related_id": f"E{eid-1:05d}",
                           "imported_date": (d + timedelta(days=1)).isoformat()})
            eid += 1
    if bank and rnd.random() < 0.25:
        events.append({"event_id": f"E{eid:05d}", "user_id": uid, "event_date": (pay_date + timedelta(days=5)).isoformat(),
                       "event_type": "sync_failed", "note": "Bank transactions missing for 3+ days"})
        eid += 1
    for _ in range(rnd.randint(0, 3)):
        d = pay_date + timedelta(days=rnd.randint(0, 29))
        events.append({"event_id": f"E{eid:05d}", "user_id": uid, "event_date": d.isoformat(), "event_type": "ai_insight_open"})
        eid += 1
        insights.append({"insight_id": f"I{len(insights)+1:04d}", "event_id": f"E{eid-1:05d}", "user_id": uid,
                         "generated_date": d.isoformat(), "insight_type": "spending_summary", "window_days": 14,
                         "category": "All categories", "claimed_amount_usd": round(rnd.uniform(20, 300), 2),
                         "insight_text": "Synthetic insight", "user_feedback": rnd.choice(["", "thumbs_up", "thumbs_down"])})


def write(name, rows):
    path = os.path.join(out, name)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in cols})
    print(path, len(rows))


write("users.csv", users)
write("events.csv", events)
write("insights.csv", insights)
