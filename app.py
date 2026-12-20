import json
import os
import pandas as pd
import psycopg2
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Najih 2026", layout="wide")

# Hide default Streamlit chrome so it looks like a real web app
st.markdown(
    """
    <style>
    #MainMenu, header, footer {visibility: hidden;}
    .block-container {padding: 0 !important; max-width: 100% !important;}
    div[data-testid="stSidebar"] {display: none;}
    </style>
    """,
    unsafe_allow_html=True,
)

db_url = st.secrets.get("DATABASE_URL") or os.getenv("DATABASE_URL")
if not db_url:
    st.error("Tsy hita ny DATABASE_URL ao amin'ny Secrets.")
    st.stop()

VIEWS = {
    "formalisation": "v_formalisation_filtre",
    "spo": "v_spo_filtre",
    "csj": "v_csj_filtre",
}


@st.cache_data(ttl=120)
def fetch_all_views(url: str) -> dict:
    payload = {}
    with psycopg2.connect(url) as conn:
        for key, view_name in VIEWS.items():
            try:
                df = pd.read_sql(f"SELECT * FROM {view_name}", conn)
                df = df.fillna("")
                payload[key] = {
                    "view": view_name,
                    "columns": list(df.columns),
                    "rows": df.astype(str).to_dict(orient="records"),
                    "error": None,
                }
            except Exception as exc:
                payload[key] = {
                    "view": view_name,
                    "columns": [],
                    "rows": [],
                    "error": str(exc),
                }
    return payload


data = fetch_all_views(db_url)
data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

html_ui = f"""
<!DOCTYPE html>
<html lang="mg">
<head>
<meta charset="UTF-8" />
<style>
  :root {{
    --bg: #0f172a;
    --panel: #111827;
    --card: #ffffff;
    --ink: #0f172a;
    --muted: #64748b;
    --line: #e2e8f0;
    --accent: #0ea5e9;
    --accent-dark: #0284c7;
  }}
  * {{ box-sizing: border-box; font-family: Inter, system-ui, -apple-system, sans-serif; }}
  body {{ margin: 0; background: #f1f5f9; color: var(--ink); }}
  .layout {{ display: flex; min-height: 100vh; }}
  .sidebar {{
    width: 240px; background: var(--bg); color: #e2e8f0;
    padding: 24px 16px; display: flex; flex-direction: column; gap: 8px;
  }}
  .brand {{ font-size: 18px; font-weight: 700; color: #fff; padding: 0 12px 18px; border-bottom: 1px solid #1e293b; }}
  .brand span {{ display: block; font-size: 12px; font-weight: 400; color: #94a3b8; margin-top: 4px; }}
  .nav-btn {{
    width: 100%; text-align: left; background: transparent; border: 0;
    color: #cbd5e1; padding: 12px 14px; border-radius: 10px; cursor: pointer;
    font-size: 14px; font-weight: 500; transition: .15s;
  }}
  .nav-btn:hover {{ background: #1e293b; color: #fff; }}
  .nav-btn.active {{ background: var(--accent); color: #fff; font-weight: 600; }}
  .main {{ flex: 1; padding: 24px 28px; overflow: hidden; }}
  .topbar {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; margin-bottom: 20px;
  }}
  .title h1 {{ margin: 0; font-size: 22px; }}
  .title p {{ margin: 4px 0 0; font-size: 13px; color: var(--muted); }}
  .actions {{ display: flex; gap: 10px; align-items: center; }}
  .search {{
    padding: 10px 14px; border: 1px solid var(--line); border-radius: 10px;
    background: #fff; min-width: 260px; font-size: 14px; outline: none;
  }}
  .search:focus {{ border-color: var(--accent); }}
  .btn {{
    padding: 10px 16px; border-radius: 10px; border: 0; cursor: pointer;
    font-size: 13px; font-weight: 600; background: var(--accent); color: #fff;
  }}
  .btn:hover {{ background: var(--accent-dark); }}
  .btn.secondary {{ background: #fff; color: var(--ink); border: 1px solid var(--line); }}
  .kpis {{ display: grid; grid-template-columns: repeat(3, minmax(160px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{
    background: var(--card); border: 1px solid var(--line); border-radius: 14px;
    padding: 16px 18px; box-shadow: 0 1px 2px rgba(15,23,42,.04);
  }}
  .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .04em; }}
  .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 6px; }}
  .table-wrap {{
    background: var(--card); border: 1px solid var(--line); border-radius: 14px;
    overflow: auto; max-height: 62vh; box-shadow: 0 1px 2px rgba(15,23,42,.04);
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{
    position: sticky; top: 0; background: #f8fafc; color: #334155;
    text-align: left; padding: 12px 14px; border-bottom: 1px solid var(--line);
    white-space: nowrap; font-weight: 600;
  }}
  td {{
    padding: 10px 14px; border-bottom: 1px solid #f1f5f9;
    white-space: nowrap; color: #1e293b;
  }}
  tr:hover td {{ background: #f8fafc; }}
  .err {{
    background: #fef2f2; border: 1px solid #fecaca; color: #991b1b;
    padding: 14px 16px; border-radius: 12px; font-size: 14px;
  }}
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <div class="brand">Najih Portal<span>Suivi 2026 • Neon</span></div>
    <button class="nav-btn active" data-tab="formalisation">Formalisation (2026)</button>
    <button class="nav-btn" data-tab="spo">SPO Effectivité</button>
    <button class="nav-btn" data-tab="csj">CSJ Remarques</button>
  </aside>
  <main class="main">
    <div class="topbar">
      <div class="title">
        <h1 id="pageTitle">Formalisation (2026)</h1>
        <p id="pageSub">Vue: v_formalisation_filtre</p>
      </div>
      <div class="actions">
        <input id="searchInput" class="search" type="text" placeholder="Karohy ao anaty tableau..." />
        <button id="exportBtn" class="btn">Export CSV</button>
      </div>
    </div>
    <div class="kpis">
      <div class="kpi"><div class="label">Total lignes</div><div class="val" id="kpiTotal">0</div></div>
      <div class="kpi"><div class="label">Lignes filtrées</div><div class="val" id="kpiFiltered">0</div></div>
      <div class="kpi"><div class="label">Colonnes</div><div class="val" id="kpiCols">0</div></div>
    </div>
    <div id="errBox" class="err" style="display:none;"></div>
    <div class="table-wrap">
      <table>
        <thead id="thead"></thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
  </main>
</div>

<script>
const DB = {data_json};
const TITLES = {{
  formalisation: "Formalisation (2026)",
  spo: "SPO Effectivité",
  csj: "CSJ Remarques"
}};
let currentTab = "formalisation";
let currentRows = [];

function esc(v) {{
  return String(v ?? "").replace(/[&<>"']/g, m => ({{
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }}[m]));
}}

function render() {{
  const pack = DB[currentTab];
  const q = document.getElementById("searchInput").value.trim().toLowerCase();
  document.getElementById("pageTitle").textContent = TITLES[currentTab];
  document.getElementById("pageSub").textContent = "Vue: " + pack.view;

  const errBox = document.getElementById("errBox");
  if (pack.error) {{
    errBox.style.display = "block";
    errBox.textContent = "Erreur SQL: " + pack.error;
  }} else {{
    errBox.style.display = "none";
  }}

  const cols = pack.columns || [];
  const rows = pack.rows || [];
  currentRows = !q ? rows : rows.filter(r =>
    cols.some(c => String(r[c] ?? "").toLowerCase().includes(q))
  );

  document.getElementById("kpiTotal").textContent = rows.length.toLocaleString();
  document.getElementById("kpiFiltered").textContent = currentRows.length.toLocaleString();
  document.getElementById("kpiCols").textContent = cols.length;

  document.getElementById("thead").innerHTML =
    "<tr>" + cols.map(c => "<th>" + esc(c) + "</th>").join("") + "</tr>";

  document.getElementById("tbody").innerHTML = currentRows.map(r =>
    "<tr>" + cols.map(c => "<td>" + esc(r[c]) + "</td>").join("") + "</tr>"
  ).join("");
}}

document.querySelectorAll(".nav-btn").forEach(btn => {{
  btn.addEventListener("click", () => {{
    document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    currentTab = btn.dataset.tab;
    render();
  }});
}});

document.getElementById("searchInput").addEventListener("input", render);

document.getElementById("exportBtn").addEventListener("click", () => {{
  const pack = DB[currentTab];
  const cols = pack.columns || [];
  if (!cols.length) return;
  const csv = [
    cols.map(c => '"' + String(c).replace(/"/g, '""') + '"').join(","),
    ...currentRows.map(r => cols.map(c => '"' + String(r[c] ?? "").replace(/"/g, '""') + '"').join(","))
  ].join("\\n");
  const blob = new Blob(["\\uFEFF" + csv], {{ type: "text/csv;charset=utf-8;" }});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = pack.view + ".csv";
  a.click();
  URL.revokeObjectURL(url);
}});

render();
</script>
</body>
</html>
"""

components.html(html_ui, height=820, scrolling=False)
