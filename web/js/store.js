// Історія запусків аналізу.
// Якщо працює scripts/serve.py: історія зберігається у файл data/history/runs.json.
// Інакше (звичайний http.server або file://): резервно в localStorage браузера.
(function (root) {
  const KEY = "pocket.history.v1";
  const API = "api/history";
  let mode = "local";
  let warning = "";

  async function init() {
    try {
      const r = await fetch(API, { cache: "no-store" });
      const ct = r.headers.get("content-type") || "";
      if (r.ok && ct.includes("application/json")) {
        mode = "file";
        warning = "";
        return mode;
      }
    } catch (e) { /* немає сервера */ }
    mode = "local";
    warning = "Сервер історії не запущено: історія зберігається лише в цьому браузері. Запустіть python3 scripts/serve.py.";
    return mode;
  }

  function localLoad() {
    try {
      const raw = localStorage.getItem(KEY);
      const list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (e) {
      warning = "Сховище браузера недоступне: історія не збережеться.";
      return [];
    }
  }

  async function load() {
    if (mode === "file") {
      const r = await fetch(API, { cache: "no-store" });
      if (!r.ok) throw new Error("Не вдалося прочитати історію з файлу");
      const d = await r.json();
      return Array.isArray(d.runs) ? d.runs : [];
    }
    return localLoad();
  }

  async function save(list) {
    if (mode === "file") {
      const r = await fetch(API, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format: "pocket-history", version: 1, runs: list }),
      });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw new Error(j.error || "Не вдалося записати історію у файл");
      }
      return true;
    }
    try {
      localStorage.setItem(KEY, JSON.stringify(list));
      return true;
    } catch (e) {
      warning = "Не вдалося зберегти історію в браузері (можливо, закінчилось місце).";
      return false;
    }
  }

  async function add(run) {
    const list = await load();
    list.unshift(run);
    await save(list);
    return list;
  }

  async function remove(id) {
    const list = (await load()).filter((r) => r.id !== id);
    await save(list);
    return list;
  }

  function exportJson(list) {
    return JSON.stringify({ format: "pocket-history", version: 1, runs: list }, null, 2);
  }

  async function importJson(text) {
    const data = JSON.parse(text);
    const runs = Array.isArray(data) ? data : data.runs;
    if (!Array.isArray(runs)) throw new Error("Очікується історія з полем runs");
    const list = await load();
    const ids = new Set(list.map((r) => r.id));
    let added = 0;
    for (const r of runs) {
      if (r && r.id && !ids.has(r.id)) { list.push(r); ids.add(r.id); added++; }
    }
    list.sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1));
    await save(list);
    return { list: list, added: added };
  }

  root.PocketStore = {
    init, load, add, remove, exportJson, importJson,
    mode: () => mode,
    warning: () => warning,
  };
})(window);
