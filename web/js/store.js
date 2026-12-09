// Історія запусків аналізу. Зберігається в localStorage браузера (лише зведені результати, не самі дані).
(function (root) {
  const KEY = "pocket.history.v1";
  let warning = "";

  function load() {
    try {
      const raw = localStorage.getItem(KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (e) {
      warning = "Сховище браузера недоступне: історія не збережеться між сесіями.";
      return [];
    }
  }

  function save(list) {
    try {
      localStorage.setItem(KEY, JSON.stringify(list));
      warning = "";
      return true;
    } catch (e) {
      warning = "Не вдалося зберегти історію (можливо, закінчилось місце у браузері).";
      return false;
    }
  }

  function add(run) {
    const list = load();
    list.unshift(run);
    save(list);
    return list;
  }

  function remove(id) {
    const list = load().filter((r) => r.id !== id);
    save(list);
    return list;
  }

  function exportJson(list) {
    return JSON.stringify({ format: "pocket-history", version: 1, runs: list }, null, 2);
  }

  // Імпорт: додає запуски, яких ще немає (за id), решта лишається.
  function importJson(text) {
    const data = JSON.parse(text);
    const runs = Array.isArray(data) ? data : data.runs;
    if (!Array.isArray(runs)) throw new Error("Очікується історія з полем runs");
    const list = load();
    const ids = new Set(list.map((r) => r.id));
    let added = 0;
    for (const r of runs) {
      if (r && r.id && !ids.has(r.id)) { list.push(r); ids.add(r.id); added++; }
    }
    list.sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1));
    save(list);
    return { list: list, added: added };
  }

  root.PocketStore = { load, add, remove, exportJson, importJson, warning: () => warning };
})(window);
