"""Manager-facing, bilingual AI SQL Analytics proof of concept.

Run: python -m streamlit run dashboard.py
Requires: sales.db in the same folder; safe_sql_agent.py for Live AI mode.
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "sales.db"

st.set_page_config(
    page_title="Enterprise AI Analytics | PoC",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """<style>
    .block-container {padding-top: 1.7rem; max-width: 1350px;}
    div[data-testid="stMetric"] {background: #f5f7fb; padding: 15px;
        border: 1px solid #e5eaf1; border-radius: 12px;}
    .small-note {color: #64748b; font-size: 0.88rem;}
    </style>""",
    unsafe_allow_html=True,
)

# Demo queries are authored by the application, not by the model or the user.
# This allowlist is the reliable presentation path and is intentionally narrow.
DEMO_QUERIES = {
    "sales_by_region": {
        "en": "Total sales by region",
        "ar": "ما إجمالي المبيعات حسب المنطقة؟",
        "sql": """SELECT region, SUM(amount) AS total_sales
                  FROM sales GROUP BY region
                  ORDER BY total_sales DESC, region ASC""",
        "insight": "Regional sales are concentrated in the highest-performing regions.",
    },
    "sales_by_product": {
        "en": "Total sales by product",
        "ar": "اعرض إجمالي المبيعات حسب المنتج",
        "sql": """SELECT product, SUM(amount) AS total_sales
                  FROM sales GROUP BY product
                  ORDER BY total_sales DESC, product ASC""",
        "insight": "Compare products to identify which contributes most to sales.",
    },
    "monthly_sales": {
        "en": "Monthly sales trend",
        "ar": "اعرض المبيعات حسب الشهر",
        "sql": """SELECT substr(sale_date, 1, 7) AS sales_month,
                         SUM(amount) AS total_sales
                  FROM sales GROUP BY substr(sale_date, 1, 7)
                  ORDER BY sales_month""",
        "insight": "Monthly totals reveal changes over the sample period.",
    },
    "transaction_count": {
        "en": "How many sales transactions?",
        "ar": "كم عدد عمليات البيع؟",
        "sql": "SELECT COUNT(*) AS transaction_count FROM sales",
        "insight": "This is the number of sales records in the sample dataset.",
    },
    "total_sales": {
        "en": "What is the total sales amount?",
        "ar": "ما إجمالي المبيعات؟",
        "sql": "SELECT SUM(amount) AS total_sales FROM sales",
        "insight": "This is the total sales amount across all sample records.",
    },
}


def readonly_connection():
    if not DB_PATH.is_file():
        raise FileNotFoundError(
            f"Missing {DB_PATH.name}. Run python create_database.py first."
        )
    conn = sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    return conn


def read_demo_query(sql):
    # Only this function's callers supply SQL, from DEMO_QUERIES above.
    with readonly_connection() as conn:
        return pd.read_sql_query(sql, conn)


def get_kpis():
    # Fixed, trusted application SQL. No LLM-generated content is used here.
    with readonly_connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0), COUNT(*), "
            "COUNT(DISTINCT region), COUNT(DISTINCT product) FROM sales"
        ).fetchone()
    return float(row[0]), int(row[1]), int(row[2]), int(row[3])


def execute_live(question):
    # Import only on demand so Demo Mode works without the agent/Ollama.
    from safe_sql_agent import generate_sql, validate_sql, execute_sql

    generated = generate_sql(question)
    approved = validate_sql(generated)
    columns, rows, truncated = execute_sql(approved)
    return generated, pd.DataFrame(rows, columns=columns), truncated


def draw_result(df):
    if df.empty:
        st.info("The query returned no rows.")
        return

    st.subheader("📋 Query results")
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Chart only if a result has a category/date and a numeric measure.
    numeric_cols = list(df.select_dtypes(include="number").columns)
    category_cols = [c for c in df.columns if c not in numeric_cols]
    if numeric_cols and category_cols and len(df) > 1:
        x_col = category_cols[0]
        y_col = numeric_cols[0]
        st.subheader("📊 Visualization")
        if "month" in x_col.lower() or "date" in x_col.lower():
            fig = px.line(df, x=x_col, y=y_col, markers=True)
        else:
            fig = px.bar(df, x=x_col, y=y_col, text_auto=",.0f")
        fig.update_layout(height=370, margin=dict(l=10, r=10, t=25, b=10))
        st.plotly_chart(fig, use_container_width=True)


def grounded_insight(df, demo_key=None):
    if df.empty:
        return "No matching records were returned."
    numeric_cols = list(df.select_dtypes(include="number").columns)
    category_cols = [c for c in df.columns if c not in numeric_cols]
    if numeric_cols and category_cols:
        measure = numeric_cols[0]
        category = category_cols[0]
        valid = df.dropna(subset=[measure])
        if not valid.empty:
            max_val = valid[measure].max()
            winners = valid.loc[valid[measure] == max_val, category].astype(str).tolist()
            names = ", ".join(winners)
            return f"Highest {measure.replace('_', ' ')}: {names} ({max_val:,.2f})."
    if len(df) == 1 and len(numeric_cols) == 1:
        measure = numeric_cols[0]
        value = df.iloc[0][measure]
        if pd.notna(value):
            return f"{measure.replace('_', ' ').capitalize()}: {value:,.2f}."
    return f"The query returned {len(df)} row(s). Review the table for details."


st.title("📊 Enterprise AI Analytics Assistant")
st.caption("Management proof of concept | Local AI + approved sample sales data")

with st.sidebar:
    st.header("⚙️ Demonstration settings")
    mode = st.radio("Execution mode", ["Safe Demo Mode", "Live AI Mode"], index=0)
    language = st.radio("Interface language / لغة الواجهة", ["English", "العربية"], index=0)
    st.divider()
    st.info(
        "**Safe Demo Mode** executes only predefined queries.\n\n"
        "**Live AI Mode** generates SQL with Ollama, then passes it through "
        "your existing validator and read-only executor."
    )
    st.warning("Sample data only. Not connected to production systems.")
    st.caption("Local dashboard: http://localhost:8501")

try:
    sales_total, transactions, regions, products = get_kpis()
except Exception as error:
    st.error(f"Could not open the sample database: {error}")
    st.stop()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total sales (SAR)" if language == "English" else "إجمالي المبيعات (ريال)", f"{sales_total:,.0f}")
k2.metric("Transactions" if language == "English" else "العمليات", f"{transactions:,}")
k3.metric("Regions" if language == "English" else "المناطق", regions)
k4.metric("Products" if language == "English" else "المنتجات", products)

st.divider()

if mode == "Safe Demo Mode":
    st.subheader("💬 Ask a business question | اسأل سؤالاً عن الأعمال")
    keys = list(DEMO_QUERIES)
    selection = st.selectbox(
        "Select a reliable presentation scenario",
        keys,
        format_func=lambda k: DEMO_QUERIES[k]["ar" if language == "العربية" else "en"],
    )
    st.caption("The demonstration uses an approved query, not model-generated SQL.")
    if st.button("Run demo question / تنفيذ السؤال", type="primary"):
        try:
            entry = DEMO_QUERIES[selection]
            df = read_demo_query(entry["sql"])
            st.session_state["result"] = {
                "mode": "demo", "question": entry["ar" if language == "العربية" else "en"],
                "sql": entry["sql"], "data": df, "truncated": False,
            }
        except Exception as error:
            st.error(f"Demo query failed: {error}")
else:
    st.subheader("🤖 Ask the local AI | اسأل الذكاء الاصطناعي")
    with st.form("ai_question"):
        question = st.text_input(
            "Question / السؤال",
            placeholder="ما إجمالي المبيعات حسب المنطقة؟",
        )
        submitted = st.form_submit_button("Ask AI / اسأل", type="primary")
    if submitted:
        if not question.strip():
            st.warning("Enter a question first.")
        else:
            with st.spinner("Generating and validating SQL locally..."):
                try:
                    sql, df, truncated = execute_live(question.strip())
                    st.session_state["result"] = {
                        "mode": "live", "question": question.strip(),
                        "sql": sql, "data": df, "truncated": truncated,
                    }
                except Exception as error:
                    st.session_state.pop("result", None)
                    st.error(f"Query rejected or failed: {type(error).__name__}: {error}")
                    st.info("For your manager presentation, switch to Safe Demo Mode.")

result = st.session_state.get("result")
if result and result["mode"] == ("demo" if mode == "Safe Demo Mode" else "live"):
    st.divider()
    st.caption(f"Question: {result['question']}")
    draw_result(result["data"])
    st.subheader("💡 Data-grounded insight")
    st.success(grounded_insight(result["data"]))
    if result["truncated"]:
        st.warning("The result was limited to the first 100 rows.")
    with st.expander("🔍 SQL transparency and governance"):
        st.code(result["sql"], language="sql")
        if result["mode"] == "demo":
            st.write("**Execution:** Predefined allowlisted SQL; read-only SQLite database.")
        else:
            st.write("**Execution:** Ollama → existing SQL validator → read-only SQLite executor.")
        st.caption("Prototype controls only; not a substitute for enterprise security review.")
    csv_bytes = result["data"].to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ Download results as CSV",
        data=csv_bytes,
        file_name="ai_analytics_results.csv",
        mime="text/csv",
    )
else:
    st.info("Select a question and run it to see the results.")

st.divider()
st.caption(
    "PoC limitations: sample dataset; single-machine demonstration; "
    "no production SQL Server connection; no enterprise authentication or audit integration."
)
