import os
import pandas as pd
import psycopg2
import streamlit as st

st.set_page_config(page_title="Suivi Neon", layout="wide")
st.title("Suivi Neon — Vues filtrées")

db_url = st.secrets.get("DATABASE_URL") or os.getenv("DATABASE_URL")
if not db_url:
    db_url = st.text_input(
        "Neon DATABASE_URL (postgresql://...)",
        type="password",
        help="Tsara kokoa raha apetraka ao amin'ny Streamlit Cloud Secrets",
    )

VIEWS = {
    "Formalisation (2026)": "v_formalisation_filtre",
    "SPO": "v_spo_filtre",
    "CSJ": "v_csj_filtre",
}


@st.cache_data(ttl=120)
def load_view(url: str, view_name: str) -> pd.DataFrame:
    with psycopg2.connect(url) as conn:
        return pd.read_sql(f"SELECT * FROM {view_name}", conn)


if not db_url:
    st.info("Ampidiro ny DATABASE_URL Neon mba hampisehoana ny angona.")
    st.stop()

col_a, col_b = st.columns([2, 1])
with col_a:
    choice = st.selectbox("Safidio ny vue", list(VIEWS.keys()))
with col_b:
    if st.button("Avereno alaina (Refresh)"):
        st.cache_data.clear()

view_name = VIEWS[choice]

try:
    df = load_view(db_url, view_name)
except Exception as exc:
    st.error(f"Tsy afaka namaky ny {view_name}: {exc}")
    st.stop()

query = st.text_input("Karohy (agence, gestionnaire, code client...)", "")
if query.strip():
    q = query.strip().lower()
    mask = df.apply(
        lambda row: row.astype(str).str.lower().str.contains(q, na=False).any(),
        axis=1,
    )
    df_view = df[mask]
else:
    df_view = df

st.caption(f"`{view_name}` — {len(df_view)} / {len(df)} lignes")
st.dataframe(df_view, use_container_width=True, hide_index=True)

csv_bytes = df_view.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="Export CSV",
    data=csv_bytes,
    file_name=f"{view_name}.csv",
    mime="text/csv",
)
