// Правила виявлення проблем у даних. Порт prototype у pocket_check/rules.py.
// Вхід: події користувача і дата as_of. Вихід: стан даних і текст для користувача.
(function (root) {
  const WINDOW_DAYS = 14;
  const SYNC_WINDOW_DAYS = 7;
  const SYNC_GAP_DAYS = 2;
  const MIN_CATEGORY_FIXES = 3;
  const CATEGORY_LOOKBACK_DAYS = 90;
  const TX_TYPES = ["transaction", "duplicate_transaction"];
  const DAY = 86400000;

  function toDate(s) {
    // приймає "YYYY-MM-DD" або ISO-рядок; час відкидаємо, рахуємо в UTC
    return new Date(String(s).slice(0, 10) + "T00:00:00Z");
  }
  function daysBetween(a, b) {
    return Math.round((toDate(a) - toDate(b)) / DAY);
  }
  function inWindow(ev, asOf, days) {
    const start = new Date(asOf.getTime() - (days - 1) * DAY);
    const d = toDate(ev.event_date);
    return d >= start && d <= asOf;
  }
  function isTx(ev) {
    return TX_TYPES.includes(ev.event_type) && ev.amount_usd !== null && ev.amount_usd !== undefined;
  }
  function round2(x) {
    return Math.round(x * 100) / 100;
  }

  function run(events, asOfStr) {
    const asOf = toDate(asOfStr);
    const ev = events;

    const win = ev.filter((e) => inWindow(e, asOf, WINDOW_DAYS));
    const tx = win.filter(isTx).sort((a, b) =>
      a.event_date === b.event_date ? (a.event_id < b.event_id ? -1 : 1) : a.event_date < b.event_date ? -1 : 1
    );

    // дублі: та сама сума, продавець і дата; перший рядок лишаємо
    const seen = new Set();
    const dups = [];
    for (const t of tx) {
      const key = [t.amount_usd, t.merchant, t.event_date.slice(0, 10)].join("|");
      if (seen.has(key)) dups.push(t);
      else seen.add(key);
    }

    // збої синхронізації: 7-денне вікно
    const w7 = ev.filter((e) => inWindow(e, asOf, SYNC_WINDOW_DAYS));
    const failed = w7.filter((e) => e.event_type === "sync_failed").length;
    const late = w7
      .filter(isTx)
      .filter((t) => daysBetween(t.imported_date, t.event_date) >= SYNC_GAP_DAYS).length;

    // категорії: узагальнюємо лише від MIN_CATEGORY_FIXES однакових виправлень за 90 днів
    const l90 = ev.filter((e) => inWindow(e, asOf, CATEGORY_LOOKBACK_DAYS));
    const counts = new Map();
    for (const f of l90.filter((e) => e.event_type === "category_corrected")) {
      const k = f.merchant + "\u0000" + f.corrected_category;
      counts.set(k, (counts.get(k) || 0) + 1);
    }
    const rules = {};
    for (const [k, n] of counts) {
      if (n >= MIN_CATEGORY_FIXES) {
        const [merchant, cat] = k.split("\u0000");
        rules[merchant] = cat;
      }
    }
    const correctedIds = new Set(
      ev.filter((e) => e.event_type === "category_corrected" && e.related_id).map((e) => e.related_id)
    );
    const suggestions = tx
      .filter((t) => rules[t.merchant] !== undefined && rules[t.merchant] !== t.category && !correctedIds.has(t.event_id))
      .map((t) => ({ event_id: t.event_id, merchant: t.merchant, system: t.category, suggest: rules[t.merchant] }));

    const dataIssue = dups.length > 0 || failed > 0 || late > 0 || suggestions.length > 0;
    const dupSum = round2(dups.reduce((s, t) => s + t.amount_usd, 0));
    const messages = [];
    if (dups.length) messages.push(`Схоже на дубль: ${dups.length} транзакція на $${dupSum}. Видалити? (можна відмінити)`);
    if (failed || late) messages.push("Частина транзакцій із банку, ймовірно, ще не надійшла. Суми за період можуть бути неповними.");
    if (suggestions.length) messages.push(`${suggestions.length} транзакцій можуть мати неправильну категорію. Є пропозиції, зміни за вами.`);

    const dupIds = new Set(dups.map((t) => t.event_id));
    return {
      as_of: asOfStr,
      tx_in_window: tx.length,
      data_issue: dataIssue,
      show_spending_claim: !dataIssue,
      total_raw_usd: round2(tx.reduce((s, t) => s + t.amount_usd, 0)),
      total_clean_usd: round2(tx.filter((t) => !dupIds.has(t.event_id)).reduce((s, t) => s + t.amount_usd, 0)),
      dup_candidates: dups.map((t) => t.event_id),
      sync: { sync_failed_events: failed, late_imports: late },
      category_suggestions: suggestions,
      messages,
    };
  }

  root.PocketRules = { run, WINDOW_DAYS, SYNC_WINDOW_DAYS, SYNC_GAP_DAYS, MIN_CATEGORY_FIXES, CATEGORY_LOOKBACK_DAYS };
})(window);
