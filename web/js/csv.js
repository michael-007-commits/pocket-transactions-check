// Розбір і формування CSV без залежностей. Підтримує лапки, коми і переноси рядків у полях.
(function (root) {
  function parse(text) {
    if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
    const rows = [];
    let row = [], field = "", inQuotes = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (inQuotes) {
        if (c === '"') {
          if (text[i + 1] === '"') { field += '"'; i++; } else { inQuotes = false; }
        } else field += c;
      } else if (c === '"') {
        inQuotes = true;
      } else if (c === ",") {
        row.push(field); field = "";
      } else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        row.push(field); rows.push(row); row = []; field = "";
      } else field += c;
    }
    if (field.length || row.length) { row.push(field); rows.push(row); }
    const rawHeader = rows.shift() || [];
    const header = rawHeader.map((h) => h.trim());
    return rows
      .filter((r) => r.some((v) => v !== ""))
      .map((r) => {
        const o = {};
        header.forEach((h, i) => { o[h] = r[i] === undefined ? "" : r[i]; });
        return o;
      });
  }

  function escape(v) {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }

  function stringify(rows, columns) {
    const cols = columns || Array.from(rows.reduce((set, r) => { Object.keys(r).forEach((k) => set.add(k)); return set; }, new Set()));
    const lines = [cols.map(escape).join(",")];
    for (const r of rows) lines.push(cols.map((c) => escape(r[c])).join(","));
    return lines.join("\n") + "\n";
  }

  root.PocketCsv = { parse, stringify };
})(window);
