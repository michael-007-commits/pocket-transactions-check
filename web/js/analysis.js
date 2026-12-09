// Аналіз даних: утримання, проблеми і правила. Порт логіки з аналізу Task 1 і prototype.
(function (root) {
  const REQUIRED = {
    users: ["user_id", "initial_payment", "first_renewal", "bank_connected"],
    events: ["user_id", "event_date", "event_type"],
  };

  function validate(kind, rows) {
    if (!REQUIRED[kind]) return "";
    if (!rows.length) return "Файл порожній";
    const missing = REQUIRED[kind].filter((c) => !(c in rows[0]));
    return missing.length ? "Немає колонок: " + missing.join(", ") : "";
  }

  function rate(list, pred) {
    const n = list.length;
    const r = n ? list.filter(pred).length / n : 0;
    return { n: n, renewal: r };
  }

  // Квартилі як у pandas.qcut по рангах (1..n): межі на 25/50/75 перцентилях рангів
  function quartileOf(rank1, n) {
    const q25 = 1 + 0.25 * (n - 1), q50 = 1 + 0.5 * (n - 1), q75 = 1 + 0.75 * (n - 1);
    if (rank1 <= q25) return 0;
    if (rank1 <= q50) return 1;
    if (rank1 <= q75) return 2;
    return 3;
  }

  function analyze(usersRows, eventsRows, opts) {
    const asOf = opts && opts.asOf ? opts.asOf : maxDate(eventsRows);
    const byUser = new Map();
    for (const e of eventsRows) {
      if (!byUser.has(e.user_id)) byUser.set(e.user_id, []);
      byUser.get(e.user_id).push(e);
    }
    const paid = usersRows
      .filter((u) => u.initial_payment === "paid")
      .map((u) => {
        const evs = byUser.get(u.user_id) || [];
        const opens = evs.filter((e) => e.event_type === "ai_insight_open").length;
        const nonOpen = evs.filter((e) => e.event_type !== "ai_insight_open").length;
        const has = (t) => evs.some((e) => e.event_type === t);
        return {
          user_id: u.user_id,
          renewed: u.first_renewal === "paid",
          bank: String(u.bank_connected) === "1",
          opened: opens > 0,
          nonOpen: nonOpen,
          sync: has("sync_failed"),
          dup: has("duplicate_transaction"),
          cat: has("category_corrected"),
          support: has("support_ticket"),
          cancelReason: u.cancel_reason || "",
          events: evs,
        };
      });

    const pct = (x) => Math.round(x * 1000) / 10; // одна десята відсотка
    const r = (list) => rate(list, (p) => p.renewed);

    const openers = paid.filter((p) => p.opened);
    const nonOpeners = paid.filter((p) => !p.opened);
    const gapPp = (r(openers).renewal - r(nonOpeners).renewal) * 100;

    // квартилі активності без відкриттів, рахуємо на платних
    const sorted = paid.slice().sort((a, b) => a.nonOpen - b.nonOpen);
    const quartiles = [0, 1, 2, 3].map((q) => {
      const part = sorted.filter((_, i) => quartileOf(i + 1, sorted.length) === q);
      const o = part.filter((p) => p.opened), no = part.filter((p) => !p.opened);
      return { q: q + 1, open: r(o), nonOpen: r(no), diffPp: (r(o).renewal - r(no).renewal) * 100 };
    });

    const bank = {
      connected: { open: r(paid.filter((p) => p.bank && p.opened)), non: r(paid.filter((p) => p.bank && !p.opened)) },
      notConnected: { open: r(paid.filter((p) => !p.bank && p.opened)), non: r(paid.filter((p) => !p.bank && !p.opened)) },
    };

    const anyProblem = paid.filter((p) => p.sync || p.dup || p.cat || p.support);
    const problems = {
      sync: r(paid.filter((p) => p.sync)),
      dup: r(paid.filter((p) => p.dup)),
      cat: r(paid.filter((p) => p.cat)),
      support: r(paid.filter((p) => p.support)),
      any: r(anyProblem),
      none: r(paid.filter((p) => !(p.sync || p.dup || p.cat || p.support))),
    };
    const lost = paid.filter((p) => !p.renewed);
    const lostWithProblem = lost.filter((p) => p.sync || p.dup || p.cat || p.support).length;

    const cancelReasons = {};
    for (const p of lost) {
      const k = p.cancelReason || "(немає відповіді)";
      cancelReasons[k] = (cancelReasons[k] || 0) + 1;
    }

    // правила: скільки користувачів мають кандидатів на дубль, збій або пропозицію категорії
    let rulesDup = 0, rulesSync = 0, rulesCat = 0;
    if (root.PocketRules) {
      for (const p of paid) {
        // правила для кожного користувача на його останню дату (як в аналізі prototype)
        const res = root.PocketRules.run(p.events, maxDate(p.events));
        if (res.dup_candidates.length) rulesDup++;
        if (res.sync.sync_failed_events || res.sync.late_imports) rulesSync++;
        if (res.category_suggestions.length) rulesCat++;
      }
    }

    return {
      asOf: asOf,
      paid: paid.length,
      renewed: paid.filter((p) => p.renewed).length,
      renewalRate: pct(r(paid).renewal),
      openers: { n: openers.length, renewal: pct(r(openers).renewal) },
      nonOpeners: { n: nonOpeners.length, renewal: pct(r(nonOpeners).renewal) },
      gapPp: Math.round(gapPp * 10) / 10,
      quartiles: quartiles.map((q) => ({
        q: q.q, open: pct(q.open.renewal), nonOpen: pct(q.nonOpen.renewal), diffPp: Math.round(q.diffPp * 10) / 10,
      })),
      bank: {
        connectedOpen: pct(bank.connected.open.renewal), connectedNon: pct(bank.connected.non.renewal),
        notConnectedOpen: pct(bank.notConnected.open.renewal), notConnectedNon: pct(bank.notConnected.non.renewal),
      },
      problems: {
        sync: pct(problems.sync.renewal), syncN: problems.sync.n,
        dup: pct(problems.dup.renewal), dupN: problems.dup.n,
        cat: pct(problems.cat.renewal), catN: problems.cat.n,
        support: pct(problems.support.renewal), supportN: problems.support.n,
        any: pct(problems.any.renewal), anyN: problems.any.n,
        none: pct(problems.none.renewal), noneN: problems.none.n,
      },
      lost: lost.length,
      lostWithProblem: lostWithProblem,
      cancelReasons: cancelReasons,
      rules: { usersWithDup: rulesDup, usersWithSync: rulesSync, usersWithCategorySuggestion: rulesCat, perUserLastDate: true },
    };
  }

  function maxDate(rows) {
    let m = "";
    for (const e of rows) if (e.event_date && e.event_date > m) m = e.event_date;
    return m || "1970-01-01";
  }

  // Коротке описання набору: кількість рядків і відбиток вмісту (FNV-1a по тексту).
  function fingerprint(text) {
    let h = 0x811c9dc5;
    for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 0x01000193); }
    return (h >>> 0).toString(16).padStart(8, "0");
  }

  root.PocketAnalysis = { analyze, validate, fingerprint, maxDate };
})(window);
