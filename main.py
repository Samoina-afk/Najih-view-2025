import os
from urllib.parse import parse_qs, unquote, urlparse

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse

app = FastAPI(title="Najih 2026")

VIEWS = {
    "formalisation": "v_formalisation_filtre",
    "spo": "v_spo_filtre",
    "csj": "v_csj_filtre",
}


def get_conn():
    raw_url = (os.getenv("DATABASE_URL") or "").strip().strip('"').strip("'")
    if not raw_url:
        raise RuntimeError("DATABASE_URL tsy hita ao amin'ny Environment Variables.")
    parsed = urlparse(raw_url)
    qs = parse_qs(parsed.query)
    return psycopg2.connect(
        host=parsed.hostname,
        port=parsed.port or 5432,
        dbname=(parsed.path or "/neondb").lstrip("/") or "neondb",
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        sslmode=qs.get("sslmode", ["require"])[0],
        connect_timeout=15,
    )


@app.get("/api/data/{key}")
def api_data(key: str, q: str = Query(default="")):
    view = VIEWS.get(key)
    if not view:
        raise HTTPException(status_code=404, detail="Vue tsy misy")
    try:
        conn = get_conn()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(f"SELECT * FROM {view}")
                rows = cur.fetchall()
        finally:
            conn.close()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    term = q.strip().lower()
    if term:
        rows = [
            r for r in rows
            if any(term in str(v or "").lower() for v in r.values())
        ]
    columns = list(rows[0].keys()) if rows else []
    return {"view": view, "columns": columns, "rows": rows}


@app.get("/", response_class=HTMLResponse)
def index():
    return """<!DOCTYPE html>
<html lang="mg">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Najih Portal 2026</title>
<style>
  :root { --bg:#0b1220; --surface:#ffffff; --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --brand:#2563eb; }
  * { box-sizing:border-box; font-family:Inter,system-ui,sans-serif; }
  body { margin:0; display:flex; min-height:100vh; background:#f8fafc; color:var(--ink); }
  aside { width:240px; background:var(--bg); color:#e2e8f0; padding:24px 16px; display:flex; flex-direction:column; gap:8px; }
  .logo { font-size:18px; font-weight:700; color:#fff; padding:0 12px 18px; border-bottom:1px solid #1e293b; }
  .nav { border:0; background:none; color:#cbd5e1; text-align:left; padding:12px 14px; border-radius:10px; cursor:pointer; font-size:14px; }
  .nav:hover { background:#1e293b; color:#fff; }
  .nav.active { background:var(--brand); color:#fff; font-weight:600; }
  main { flex:1; padding:28px; min-width:0; }
  .top { display:flex; flex-wrap:wrap; justify-content:space-between; gap:12px; margin-bottom:20px; }
  h1 { margin:0; font-size:22px; }
  .sub { margin:4px 0 0; color:var(--muted); font-size:13px; }
  .controls { display:flex; gap:10px; }
  input { padding:10px 14px; border:1px solid var(--line); border-radius:10px; min-width:260px; background:#fff; }
  button.btn { padding:10px 16px; border:0; border-radius:10px; background:var(--brand); color:#fff; font-weight:600; cursor:pointer; }
  .cards { display:grid; grid-template-columns:repeat(3,minmax(140px,1fr)); gap:14px; margin-bottom:18px; }
  .card { background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:16px 18px; }
  .card small { color:var(--muted); text-transform:uppercase; font-size:11px; }
  .card div { font-size:26px; font-weight:700; margin-top:6px; }
  .box { background:var(--surface); border:1px solid var(--line); border-radius:14px; overflow:auto; max-height:66vh; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th { position:sticky; top:0; background:#f1f5f9; padding:12px 14px; text-align:left; border-bottom:1px solid var(--line); white-space:nowrap; }
  td { padding:10px 14px; border-bottom:1px solid #f1f5f9; white-space:nowrap; }
  .err { display:none; background:#fef2f2; color:#991b1b; border:1px solid #fecaca; padding:12px 14px; border-radius:10px; margin-bottom:14px; }
</style>
</head>
<body>
  <aside>
    <div class="logo">Najih Portal</div>
    <button class="nav active" data-k="formalisation">Formalisation (2026)</button>
    <button class="nav" data-k="spo">SPO Effectivité</button>
    <button class="nav" data-k="csj">CSJ Remarques</button>
  </aside>
  <main>
    <div class="top">
      <div><h1 id="title">Formalisation (2026)</h1><p class="sub" id="sub"></p></div>
      <div class="controls">
        <input id="q" type="search" placeholder="Karohy..." />
        <button class="btn" id="csv">Export CSV</button>
      </div>
    </div>
    <div class="cards">
      <div class="card"><small>Lignes</small><div id="cRows">0</div></div>
      <div class="card"><small>Colonnes</small><div id="cCols">0</div></div>
      <div class="card"><small>Etat</small><div id="cState">OK</div></div>
    </div>
    <div class="err" id="err"></div>
    <div class="box"><table><thead id="th"></thead><tbody id="tb"></tbody></table></div>
  </main>
<script>
let current = "formalisation", lastData = {columns:[], rows:[]};
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

async function load() {
  const q = document.getElementById("q").value;
  const err = document.getElementById("err");
  const res = await fetch(`/api/data/${current}?q=${encodeURIComponent(q)}`);
  const data = await res.json();
  if (!res.ok) {
    err.style.display = "block";
    err.textContent = data.detail || "Erreur serveur";
    document.getElementById("cState").textContent = "Erreur";
    return;
  }
  err.style.display = "none";
  lastData = data;
  document.getElementById("sub").textContent = "Vue: " + data.view;
  document.getElementById("cRows").textContent = data.rows.length;
  document.getElementById("cCols").textContent = data.columns.length;
  document.getElementById("cState").textContent = "OK";
  document.getElementById("th").innerHTML = "<tr>" + data.columns.map(c => `<th>${esc(c)}</th>`).join("") + "</tr>";
  document.getElementById("tb").innerHTML = data.rows.map(r =>
    "<tr>" + data.columns.map(c => `<td>${esc(r[c])}</td>`).join("") + "</tr>"
  ).join("");
}

document.querySelectorAll(".nav").forEach(b => b.onclick = () => {
  document.querySelectorAll(".nav").forEach(x => x.classList.remove("active"));
  b.classList.add("active");
  current = b.dataset.k;
  document.getElementById("title").textContent = b.textContent;
  load();
});
document.getElementById("q").oninput = load;
document.getElementById("csv").onclick = () => {
  const {columns, rows} = lastData;
  if (!columns.length) return;
  const lines = [columns.join(","), ...rows.map(r => columns.map(c => `"${String(r[c] ?? "").replace(/"/g,'""')}"`).join(","))];
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["\uFEFF" + lines.join("\n")], {type:"text/csv;charset=utf-8;"}));
  a.download = `${current}.csv`;
  a.click();
};
load();
</script>
</body>
</html>"""
