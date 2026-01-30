import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from scoring import compute_scores

# -----------------------------
# Page config + style
# -----------------------------
st.set_page_config(page_title="Student Prioritization", layout="wide")

CUSTOM_CSS = """
<style>
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    .small-muted { color: #6b7280; font-size: 0.9rem; }
    .card {
        border: 1px solid rgba(0,0,0,0.08);
        border-radius: 16px;
        padding: 14px 16px;
        background: rgba(255,255,255,0.6);
        backdrop-filter: blur(6px);
    }
    .chip {
        display:inline-block; padding: 4px 10px; border-radius: 999px;
        border: 1px solid rgba(0,0,0,0.10); margin-right: 6px; margin-bottom: 6px;
        font-size: 0.85rem;
    }
    .chip-red { background: rgba(239,68,68,0.10); }
    .chip-amber { background: rgba(245,158,11,0.12); }
    .chip-green { background: rgba(34,197,94,0.12); }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.title("🎯 Student Prioritization Dashboard")
st.markdown('<div class="small-muted">Prioritize students for pedagogical support using need (Value) and intervention difficulty (Complexity).</div>', unsafe_allow_html=True)

# -----------------------------
# Helpers
# -----------------------------
def pct(x, d=1):
    return f"{100*x:.{d}f}%"

def safe_col(df, col, default=None):
    return df[col] if col in df.columns else default

def priority_bucket(score: float) -> str:
    if score >= 0.60:
        return "High"
    if score >= 0.35:
        return "Medium"
    return "Low"

def build_flags(row):
    flags = []
    # thresholds (simple + readable)
    if row.get("FinalGrade", 20) <= 8:
        flags.append(("Low grade (≤8/20)", "chip-red"))
    if row.get("absences", 0) >= 15:
        flags.append(("High absences (≥15)", "chip-red"))
    if row.get("failures", 0) >= 2:
        flags.append(("Past failures (≥2)", "chip-amber"))
    if row.get("studytime", 4) <= 1:
        flags.append(("Very low study time", "chip-amber"))
    if (row.get("Dalc", 1) >= 4) or (row.get("Walc", 1) >= 4):
        flags.append(("High alcohol consumption", "chip-red"))
    if row.get("goout", 1) >= 4:
        flags.append(("High going out", "chip-amber"))
    return flags

def actionable_reco(row):
    recos = []
    if row.get("absences", 0) >= 15:
        recos.append("Discuss attendance causes + implement weekly attendance check-ins.")
    if row.get("studytime", 4) <= 1:
        recos.append("Set a structured study plan (2–5h/week target) + follow-up session.")
    if row.get("failures", 0) >= 2:
        recos.append("Review foundations + short diagnostic test + personalized remediation path.")
    if (row.get("Dalc", 1) >= 4) or (row.get("Walc", 1) >= 4):
        recos.append("Trigger well-being support (counselor) + family communication if appropriate.")
    if row.get("goout", 1) >= 4:
        recos.append("Time-management coaching + set weekly goals.")
    if not recos:
        recos.append("Standard follow-up: monitor progress and adapt support if needed.")
    return recos

# -----------------------------
# Sidebar: data + filters
# -----------------------------
st.sidebar.header("📦 Data")
source_choice = st.sidebar.radio("Dataset source", ["Use local file (data/exercice_data.csv)", "Upload CSV"])

if source_choice == "Upload CSV":
    uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"])
    if uploaded is None:
        st.info("Upload a CSV to start.")
        st.stop()
    df = pd.read_csv(uploaded)
else:
    df = pd.read_csv("data/exercice_data.csv")

required = ["StudentID", "FinalGrade", "absences", "studytime", "failures", "Dalc", "Walc", "goout"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error(f"Missing required columns: {missing}")
    st.stop()

scored = compute_scores(df)
scored["priority_bucket"] = scored["priority_score"].apply(priority_bucket)

# Optional: name display
has_name = ("FirstName" in scored.columns) and ("FamilyName" in scored.columns)
if has_name:
    scored["StudentName"] = scored["FirstName"].astype(str) + " " + scored["FamilyName"].astype(str)
else:
    scored["StudentName"] = scored["StudentID"].astype(str)

st.sidebar.header("🔎 Filters")
# Sex filter if exists
if "sex" in scored.columns:
    sex_vals = sorted(scored["sex"].dropna().unique().tolist())
    sex_filter = st.sidebar.multiselect("sex", sex_vals, default=sex_vals)
else:
    sex_filter = None

# Age filter if exists
if "age" in scored.columns and pd.api.types.is_numeric_dtype(scored["age"]):
    age_min, age_max = int(scored["age"].min()), int(scored["age"].max())
    age_range = st.sidebar.slider("age range", min_value=age_min, max_value=age_max, value=(age_min, age_max))
else:
    age_range = None

priority_filter = st.sidebar.multiselect("Priority bucket", ["High", "Medium", "Low"], default=["High", "Medium", "Low"])

filtered = scored.copy()
if sex_filter is not None:
    filtered = filtered[filtered["sex"].isin(sex_filter)]
if age_range is not None:
    filtered = filtered[filtered["age"].between(age_range[0], age_range[1])]
filtered = filtered[filtered["priority_bucket"].isin(priority_filter)].copy()

# -----------------------------
# Top KPIs (nice cards)
# -----------------------------
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.metric("Students", f"{len(filtered):,}")
    st.markdown("</div>", unsafe_allow_html=True)

with kpi2:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    avg_grade = float(np.nanmean(filtered["FinalGrade"])) if len(filtered) else 0.0
    st.metric("Avg FinalGrade", f"{avg_grade:.2f} / 20")
    st.markdown("</div>", unsafe_allow_html=True)

with kpi3:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    high_pct = (filtered["priority_bucket"].eq("High").mean() if len(filtered) else 0.0)
    st.metric("High priority", pct(high_pct))
    st.markdown("</div>", unsafe_allow_html=True)

with kpi4:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    low_grade_pct = (filtered["FinalGrade"].le(8).mean() if len(filtered) else 0.0)
    st.metric("Low grade (≤8/20)", pct(low_grade_pct))
    st.markdown("</div>", unsafe_allow_html=True)

st.divider()

# -----------------------------
# Tabs
# -----------------------------
tab1, tab2, tab3 = st.tabs(["🗺️ Prioritization Map", "🧑‍🎓 Student Explorer", "📊 Analytics"])

# -----------------------------
# TAB 1: Map
# -----------------------------
with tab1:
    left, right = st.columns([2.1, 1], gap="large")

    # Quadrant threshold choice
    with right:
        st.markdown("### Map settings")
        thresh_mode = st.radio("Quadrant thresholds", ["Median", "Custom"], horizontal=True)

        if thresh_mode == "Median":
            x_thr = float(filtered["value"].median()) if len(filtered) else 0.5
            y_thr = float(filtered["complexity"].median()) if len(filtered) else 0.5
            st.caption("Using medians from filtered data.")
        else:
            x_thr = st.slider("Value threshold", 0.0, 1.0, 0.50, 0.01)
            y_thr = st.slider("Complexity threshold", 0.0, 1.0, 0.50, 0.01)

        top_n = st.slider("Top N list", 5, 50, 10)

        top = filtered.sort_values("priority_score", ascending=False).head(top_n)
        st.markdown("### Top to prioritize")
        st.dataframe(
            top[["StudentID", "StudentName", "FinalGrade", "value", "complexity", "priority_score", "priority_bucket"]],
            use_container_width=True,
            hide_index=True
        )

    with left:
        st.markdown("### Value (Need) vs Complexity")
        fig = px.scatter(
            filtered,
            x="value",
            y="complexity",
            color="priority_bucket",
            hover_data=["StudentID", "StudentName", "FinalGrade", "absences", "studytime", "failures", "Dalc", "Walc", "goout"],
            size="priority_score",
            size_max=18,
            opacity=0.85,
        )

        # add quadrant lines
        fig.add_shape(type="line", x0=x_thr, x1=x_thr, y0=0, y1=1, xref="x", yref="y",
                      line=dict(width=2, dash="dot"))
        fig.add_shape(type="line", x0=0, x1=1, y0=y_thr, y1=y_thr, xref="x", yref="y",
                      line=dict(width=2, dash="dot"))

        fig.update_layout(
            height=620,
            margin=dict(l=10, r=10, t=40, b=10),
            legend_title_text="Priority",
            xaxis=dict(range=[0,1], title="Value (Need)"),
            yaxis=dict(range=[0,1], title="Complexity"),
        )
        st.plotly_chart(fig, use_container_width=True)

        st.markdown('<div class="small-muted">Top-right quadrant indicates students with high need and high intervention complexity.</div>', unsafe_allow_html=True)

# -----------------------------
# TAB 2: Student Explorer
# -----------------------------
with tab2:
    st.markdown("### Select a student")
    # pick student
    options = filtered.sort_values("priority_score", ascending=False)[["StudentID", "StudentName"]]
    student_label = options["StudentID"].astype(str) + " — " + options["StudentName"].astype(str)
    choice = st.selectbox("Student", student_label.tolist())

    chosen_id = choice.split(" — ")[0]
    row = filtered.loc[filtered["StudentID"].astype(str) == str(chosen_id)].iloc[0].to_dict()

    c1, c2 = st.columns([1.2, 1], gap="large")

    with c1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown(f"#### 🧑‍🎓 {row.get('StudentName')}  \n**StudentID:** {row.get('StudentID')}")
        if "sex" in filtered.columns:
            st.write(f"**Sex:** {row.get('sex')}")
        if "age" in filtered.columns:
            st.write(f"**Age:** {row.get('age')}")
        if "address" in filtered.columns:
            st.write(f"**Address:** {row.get('address')}")
        st.write(f"**FinalGrade:** {row.get('FinalGrade')} / 20")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("#### 🚩 Risk / Complexity flags")
        flags = build_flags(row)
        if flags:
            chips = ""
            for text, cls in flags:
                chips += f'<span class="chip {cls}">{text}</span>'
            st.markdown(chips, unsafe_allow_html=True)
        else:
            st.success("No strong risk flags under current thresholds.")

        st.markdown("#### ✅ Recommended actions")
        for r in actionable_reco(row):
            st.write(f"- {r}")

    with c2:
        st.markdown("#### Scores")
        s1, s2, s3 = st.columns(3)
        s1.metric("Value (Need)", f"{row.get('value',0):.2f}")
        s2.metric("Complexity", f"{row.get('complexity',0):.2f}")
        s3.metric("Priority", f"{row.get('priority_score',0):.2f}")

        st.markdown("#### Key indicators")
        ind = pd.DataFrame({
            "Indicator": ["absences", "studytime", "failures", "Dalc", "Walc", "goout"],
            "Value": [row.get("absences"), row.get("studytime"), row.get("failures"), row.get("Dalc"), row.get("Walc"), row.get("goout")]
        })
        st.dataframe(ind, use_container_width=True, hide_index=True)

        st.markdown("#### Quick context distribution (filtered)")
        # small chart: grade distribution
        fig_g = px.histogram(filtered, x="FinalGrade", nbins=20)
        fig_g.update_layout(height=260, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig_g, use_container_width=True)

# -----------------------------
# TAB 3: Analytics
# -----------------------------
with tab3:
    a1, a2 = st.columns([1, 1], gap="large")

    with a1:
        st.markdown("### Distributions")
        metric_choice = st.selectbox("Choose variable", ["FinalGrade", "absences", "studytime", "failures", "Dalc", "Walc", "goout", "priority_score"])
        fig = px.histogram(filtered, x=metric_choice, nbins=20)
        fig.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with a2:
        st.markdown("### Relationship with FinalGrade")
        x_choice = st.selectbox("Compare with grade (x)", ["absences", "studytime", "failures", "Dalc", "Walc", "goout", "priority_score"])
        fig2 = px.scatter(filtered, x=x_choice, y="FinalGrade", trendline="ols", opacity=0.7)
        fig2.update_layout(height=420, margin=dict(l=10, r=10, t=20, b=10))
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("### Data preview")
    st.dataframe(filtered.head(50), use_container_width=True)
