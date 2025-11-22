import streamlit as st
import pandas as pd
import numpy as np
import math
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, List, Tuple

# =============================
# Configuración base
# =============================
st.set_page_config(page_title="PIE Planner — multiobjetivo", layout="wide")
APP_DIR = Path(__file__).parent
DATA_DIR = APP_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

REQUIRED_FILES = [
    "properties.csv", "scenarios.csv", "synergies.csv", "techniques.csv",
    "weights.csv", "allocations.csv", "coverage.csv", "lab_units.csv",
    "labs.csv", "logistics.csv"
]

# =============================
# Utilidades de E/S
# =============================
@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    p = DATA_DIR / name
    if not p.exists():
        st.stop()
    return pd.read_csv(p)

@st.cache_data
def load_all() -> Dict[str, pd.DataFrame]:
    dfs = {name: load_csv(name) for name in REQUIRED_FILES}
    # Normalizaciones de texto conocidas
    if "stage" in dfs["techniques.csv" ].columns:
        dfs["techniques.csv"]["stage"] = dfs["techniques.csv"]["stage"].replace(
            {"5. Análisis microestructral": "5. Análisis microestructural"}
        )
    return dfs

def save_csv(df: pd.DataFrame, name: str):
    df.to_csv(DATA_DIR / name, index=False)

# =============================
# Núcleo de modelo / KPIs
# =============================

def productive_hours_per_day(labs_df: pd.DataFrame, lab: str) -> float:
    row = labs_df[labs_df["lab"] == lab].iloc[0]
    return float(row.get("hours_per_day", 16.0)) * float(row.get("OEE", 0.7))


def synergy_matrix(synergies_df: pd.DataFrame) -> Dict[Tuple[str,str], float]:
    S: Dict[Tuple[str,str], float] = {}
    for _, r in synergies_df.iterrows():
        t1, t2, sv = r["tech1"], r["tech2"], float(r["s_value"])
        S[(t1, t2)] = sv
        S[(t2, t1)] = sv
    return S


def build_effective_durations(tech_df: pd.DataFrame, alloc_df: pd.DataFrame,
                              lab_units_df: pd.DataFrame, labs_df: pd.DataFrame,
                              S: Dict[Tuple[str,str], float], synergy_cap: float = 0.45) -> pd.DataFrame:
    idx_cols = ["duration_hr", "setup_hr", "stage", "hotcell", "category", "technique"]
    T = tech_df.set_index("tech_id")[idx_cols].copy()

    alloc_counts = alloc_df.groupby(["lab","tech_id"], as_index=False)["samples"].sum()
    present_by_lab = alloc_counts.groupby("lab")["tech_id"].apply(set).to_dict()

    rows: List[Dict] = []
    for _, a in alloc_counts.iterrows():
        lab = a["lab"]; tech = a["tech_id"]
        base = float(T.loc[tech, "duration_hr"])
        setup = float(T.loc[tech, "setup_hr"])

        # sinergias por co-localización de técnicas en el mismo lab
        s_sum = 0.0
        for other in present_by_lab.get(lab, []):
            if other == tech:
                continue
            s_sum += S.get((tech, other), 0.0)
        s_sum = min(s_sum, float(synergy_cap))
        eff = base * (1.0 - s_sum)

        machines = int(lab_units_df[(lab_units_df["lab"] == lab) & (lab_units_df["tech_id"] == tech)]["machines"].sum())
        if machines < 0:
            machines = 0
        phpd = productive_hours_per_day(labs_df, lab)

        rows.append({
            "lab": lab, "tech_id": tech,
            "stage": T.loc[tech, "stage"], "technique": T.loc[tech, "technique"],
            "category": T.loc[tech, "category"], "hotcell": int(T.loc[tech, "hotcell"]),
            "duration_hr_eff": eff, "setup_hr": setup, "machines": machines, "phpd": phpd
        })
    return pd.DataFrame(rows)


def stage_order_key(stage_name: str):
    try:
        num = int(str(stage_name).split(".")[0])
    except Exception:
        num = 999
    return (num, str(stage_name))


def schedule_simple(eff_df: pd.DataFrame, alloc_df: pd.DataFrame, labs_df: pd.DataFrame,
                    scenario_name: str, ship_days_between_stages: float,
                    logistics_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    A = alloc_df[alloc_df["scenario"] == scenario_name].copy()
    E = eff_df.copy()
    M = A.merge(E, on=["lab","tech_id"], how="left")

    M["work_hr"] = M["samples"] * M["duration_hr_eff"] + M["setup_hr"]
    M["days_needed"] = np.where(M["machines"] > 0, M["work_hr"] / (M["machines"] * M["phpd"]), np.inf)

    stage_groups = []
    for (stage, lab), g in M.groupby(["stage","lab"]):
        d = g["days_needed"].replace(np.inf, np.nan).max()
        if np.isnan(d):
            d = np.inf
        stage_groups.append({"stage": stage, "lab": lab, "days_lab_stage": d})
    ST = pd.DataFrame(stage_groups)

    def shipping_delay_for_stage(participating_labs: List[str]) -> float:
        if len(participating_labs) <= 1:
            return 0.0
        L = logistics_df[logistics_df["scenario"] == scenario_name]
        delay = 0.0
        for a in participating_labs:
            for b in participating_labs:
                if a == b:
                    continue
                m = L[(L["origen"] == a) & (L["destino"] == b)]
                if not m.empty:
                    d = float(m["ship_days"].iloc[0]) + float(m["docs_days"].iloc[0]) + float(m.get("customs", 0).iloc[0])
                    delay = max(delay, d)
        delay += float(ship_days_between_stages or 0.0)
        return delay

    rows = []
    for stage, g in ST.groupby("stage"):
        labs_in = list(g["lab"].unique())
        dur = float(g["days_lab_stage"].max())
        ship = shipping_delay_for_stage(labs_in)
        rows.append({
            "stage": stage, "labs_involved": ",".join(labs_in),
            "stage_days": dur, "shipping_days": ship,
            "stage_plus_ship_days": (dur + ship) if math.isfinite(dur) else np.inf
        })

    timeline = pd.DataFrame(rows)
    timeline["order"] = timeline["stage"].apply(lambda s: stage_order_key(s)[0])
    timeline = timeline.sort_values(["order","stage"]).reset_index(drop=True)

    start = 0.0
    starts: List[float] = []
    ends: List[float] = []
    for _, r in timeline.iterrows():
        s = start
        e = s + r["stage_plus_ship_days"]
        starts.append(s); ends.append(e); start = e
    timeline["t_start_days"] = starts
    timeline["t_end_days"] = ends

    tech_sum = M[["lab","tech_id","technique","stage","category","hotcell","samples",
                  "duration_hr_eff","setup_hr","machines","phpd","work_hr","days_needed"]].copy()

    total_days = float(timeline["t_end_days"].max())
    denom = (tech_sum["machines"] * tech_sum["phpd"] * total_days).replace(0, np.nan)
    tech_sum["utilization_pct_day"] = (100.0 * tech_sum["work_hr"] / denom).fillna(0.0)
    return timeline, tech_sum


def coverage_score(alloc_df: pd.DataFrame, coverage_df: pd.DataFrame, props_df: pd.DataFrame) -> float:
    props_df = props_df[props_df["include"] == True].copy()
    prop_weights = props_df.set_index("prop_id")["weight_vp"].to_dict()
    cov = coverage_df.copy()
    alloc = alloc_df.groupby("tech_id", as_index=False)["samples"].sum()
    merged = cov.merge(alloc, on="tech_id", how="left").fillna({"samples": 0})

    info = 0.0
    for pid, w in prop_weights.items():
        sub = merged[merged["prop_id"] == pid]
        if sub.empty:
            continue
        max_s = sub["samples"].max() if (sub["samples"] > 0).any() else 1.0
        frac = 1.0
        for _, rr in sub.iterrows():
            c = float(rr["coverage"]) * (float(rr["samples"]) / max_s)
            c = max(0.0, min(c, 1.0))
            frac *= (1.0 - c)
        info += w * (1.0 - frac)
    return float(info)


def hotcell_load(tech_df: pd.DataFrame, alloc_df: pd.DataFrame, eff_df: pd.DataFrame, scenario_name: str) -> float:
    A = alloc_df[alloc_df["scenario"] == scenario_name].copy()
    E = eff_df.copy()
    T = tech_df.set_index("tech_id")["hotcell"].to_dict()
    M = A.merge(E, on=["lab","tech_id"], how="left")
    M["is_hot"] = M["tech_id"].map(T).fillna(0).astype(int)
    M["hot_hr"] = np.where(M["is_hot"] == 1, M["samples"] * M["duration_hr_eff"] + M["setup_hr"], 0.0)
    return float(M["hot_hr"].sum())


def risk_score(scenario_row: dict, logistics_df: pd.DataFrame, scenario_name: str) -> float:
    base = float(scenario_row.get("base_risk", 0.0) or 0.0)
    L = logistics_df[logistics_df["scenario"] == scenario_name]
    return base + float(L.get("risk_penalty", pd.Series(dtype=float)).sum())


def compute_objectives(weights_row: dict, info: float, makespan_days: float, hot_hr: float, risk: float) -> dict:
    n0 = float(weights_row.get("n0", 3) or 3.0)
    info_norm = info / (n0 + 1e-9)
    time_norm = makespan_days / 365.0
    cell_norm = hot_hr / (365.0 * 8.0)
    risk_norm = risk
    w_info = float(weights_row["w_info"]); w_time = float(weights_row["w_time"])
    w_cell = float(weights_row["w_cell"]); w_risk = float(weights_row["w_risk"])
    utility = (w_info * info_norm) - (w_time * time_norm) - (w_cell * cell_norm) - (w_risk * risk_norm)
    return dict(utility=utility, info_norm=info_norm, time_norm=time_norm, cell_norm=cell_norm, risk_norm=risk_norm)

# =============================
# Interfaz — Carga/edición de datos
# =============================
with st.sidebar:
    st.header("Datos de entrada (CSV)")
    colA, colB = st.columns([1,1])
    if colA.button("Recargar CSV"):
        st.cache_data.clear()
    if colB.download_button("Exportar paquete CSV", data=(\
            b"\n".join([(DATA_DIR/x).read_bytes() for x in []]) if False else b""), file_name="datos.zip"):
        pass

    st.caption("Sube un CSV para sustituir el existente (se guarda en ./data).")
    for fname in REQUIRED_FILES:
        up = st.file_uploader(f"Subir {fname}", type="csv", key=f"up_{fname}")
        if up is not None:
            content = up.read()
            (DATA_DIR / fname).write_bytes(content)
            st.success(f"{fname} actualizado. Pulsa 'Recargar CSV'.")

# Carga efectiva
try:
    dfs = load_all()
except Exception as e:
    st.error(f"Faltan CSV o hay error de lectura en ./data: {e}")
    st.stop()

tech = dfs["techniques.csv"]; props = dfs["properties.csv"]; cov = dfs["coverage.csv"]
sy = dfs["synergies.csv"]; labs = dfs["labs.csv"]; lab_units = dfs["lab_units.csv"]
alloc = dfs["allocations.csv"]; scen = dfs["scenarios.csv"]; weights = dfs["weights.csv"]; logi = dfs["logistics.csv"]

# =============================
# Panel rápido: Añadir celdas y tipología
# =============================
st.sidebar.header("Constructor rápido de celdas")
with st.sidebar.form("quick_cells"):
    typology = st.selectbox("Tipología", ["HotCell", "Óptica", "Mecánica", "Prep. Metalográfica", "SEM/FIB", "Recepción/Logística"]) 
    n_cells = st.number_input("Número a añadir", min_value=1, value=1, step=1)
    prefix = st.text_input("Prefijo de nombre", value=typology[:3].upper())
    hours_per_day = st.number_input("Horas/día", min_value=1.0, value=16.0, step=1.0)
    OEE = st.number_input("OEE", min_value=0.1, max_value=1.0, value=0.7, step=0.05)
    add_btn = st.form_submit_button("Añadir celdas")

if add_btn:
    labs_new = labs.copy()
    lab_units_new = lab_units.copy()

    # Heurística de asignación de técnicas por tipología
    def techs_for_typology(df: pd.DataFrame, typ: str) -> List[str]:
        if typ == "HotCell":
            return df[df["hotcell"] == 1]["tech_id"].tolist()
        if typ == "Óptica":
            m = df["stage"].astype(str).str.contains("Óptic|Microscopia", case=False, regex=True)
            return df[m]["tech_id"].tolist()
        if typ == "Mecánica":
            m = df["category"].astype(str).str.contains("mec", case=False, regex=True)
            return df[m]["tech_id"].tolist()
        if typ == "Prep. Metalográfica":
            m = df["stage"].astype(str).str.contains("preparaci|prep|metalogr", case=False, regex=True)
            return df[m]["tech_id"].tolist()
        if typ == "SEM/FIB":
            m = df["technique"].astype(str).str.contains("SEM|FIB|Lamela|Lamella", case=False, regex=True)
            return df[m]["tech_id"].tolist()
        if typ == "Recepción/Logística":
            m = df["stage"].astype(str).str.contains("recep|logis|identif|control|metrolog|desemb", case=False, regex=True)
            return df[m]["tech_id"].tolist()
        return []

    selected_techs = techs_for_typology(tech, typology)

    # Crear nuevas filas de labs y lab_units
    existing_names = set(labs_new["lab"].astype(str))
    created = []
    for i in range(1, int(n_cells) + 1):
        name = f"{prefix}_{i:02d}"
        k = 1
        while name in existing_names:
            k += 1
            name = f"{prefix}_{i:02d}_{k}"
        created.append(name)
        labs_new = pd.concat([labs_new, pd.DataFrame([{ "lab": name, "typology": typology, "hours_per_day": hours_per_day, "OEE": OEE }])], ignore_index=True)
        for t_id in selected_techs:
            lab_units_new = pd.concat([lab_units_new, pd.DataFrame([{ "lab": name, "tech_id": t_id, "machines": 1 }])], ignore_index=True)

    save_csv(labs_new, "labs.csv"); save_csv(lab_units_new, "lab_units.csv")
    st.success(f"Creadas {len(created)} celdas: {', '.join(created[:6])}{'…' if len(created)>6 else ''}")
    st.cache_data.clear()
    st.rerun()

# =============================
# Edición directa en tablas (cada variable tiene su casilla)
# =============================
st.header("Edición de variables")
col1, col2 = st.columns(2)
with col1:
    st.subheader("Labs (celdas)")
    labs_edit = st.data_editor(labs, key="ed_labs", num_rows="dynamic", use_container_width=True)
    if st.button("Guardar Labs"):
        save_csv(labs_edit, "labs.csv"); st.success("Labs guardado"); st.cache_data.clear(); st.rerun()

    st.subheader("Máquinas por lab y técnica")
    lab_units_edit = st.data_editor(lab_units, key="ed_lab_units", num_rows="dynamic", use_container_width=True)
    if st.button("Guardar Lab Units"):
        save_csv(lab_units_edit, "lab_units.csv"); st.success("Lab Units guardado"); st.cache_data.clear(); st.rerun()

    st.subheader("Técnicas")
    tech_edit = st.data_editor(tech, key="ed_tech", num_rows="dynamic", use_container_width=True)
    if st.button("Guardar Técnicas"):
        save_csv(tech_edit, "techniques.csv"); st.success("Técnicas guardado"); st.cache_data.clear(); st.rerun()

with col2:
    st.subheader("Asignación (samples por lab/tech/escenario)")
    alloc_edit = st.data_editor(alloc, key="ed_alloc", num_rows="dynamic", use_container_width=True)
    if st.button("Guardar Asignación"):
        save_csv(alloc_edit, "allocations.csv"); st.success("Asignación guardada"); st.cache_data.clear(); st.rerun()

    st.subheader("Escenarios")
    scen_edit = st.data_editor(scen, key="ed_scen", num_rows="dynamic", use_container_width=True)
    if st.button("Guardar Escenarios"):
        save_csv(scen_edit, "scenarios.csv"); st.success("Escenarios guardado"); st.cache_data.clear(); st.rerun()

    st.subheader("Pesos y Coberturas")
    weights_edit = st.data_editor(weights, key="ed_w", num_rows="dynamic", use_container_width=True)
    cov_edit = st.data_editor(cov, key="ed_cov", num_rows="dynamic", use_container_width=True)
    colwA, colwB = st.columns(2)
    if colwA.button("Guardar Pesos"):
        save_csv(weights_edit, "weights.csv"); st.success("Pesos guardado"); st.cache_data.clear(); st.rerun()
    if colwB.button("Guardar Coberturas"):
        save_csv(cov_edit, "coverage.csv"); st.success("Coberturas guardado"); st.cache_data.clear(); st.rerun()

st.divider()

# =============================
# Parámetros de ejecución / KPIs
# =============================
st.header("Parámetros y resultados")
S = synergy_matrix(sy)

# Controles de pesos
w_row = {c: weights_edit.iloc[0][c] if c in weights_edit.columns else weights.iloc[0][c] for c in ["w_info","w_time","w_cell","w_risk","n0"]}

synergy_cap = st.slider("Synergy cap", 0.0, 1.0, 0.45, 0.05)
scenario_options = scen_edit["name"].tolist() if "name" in scen_edit.columns else scen_edit["scenario"].tolist()

# Compatibilidad con posibles nombres de columna
scen_col = "name" if "name" in scen_edit.columns else "scenario"
ship_col = "ship_days_between_stages" if "ship_days_between_stages" in scen_edit.columns else "ship_days_between_stages"

sel = st.selectbox("Escenario", ["(todos)"] + scenario_options)

# Efectivas
eff = build_effective_durations(tech_edit if "ed_tech" in st.session_state else tech,
                                alloc_edit if "ed_alloc" in st.session_state else alloc,
                                lab_units_edit if "ed_lab_units" in st.session_state else lab_units,
                                labs_edit if "ed_labs" in st.session_state else labs,
                                S, synergy_cap=synergy_cap)

# Selección de escenarios a resolver
scen_df = scen_edit if sel == "(todos)" else scen_edit[scen_edit[scen_col] == sel]

results = []
tabs = st.tabs([f"Escenario: {n}" for n in scen_df[scen_col].tolist()])
for tab, (_, srow) in zip(tabs, scen_df.iterrows()):
    scen_name = srow[scen_col]
    with tab:
        timeline, tech_sum = schedule_simple(
            eff,
            alloc_edit if "ed_alloc" in st.session_state else alloc,
            labs_edit if "ed_labs" in st.session_state else labs,
            scen_name,
            srow.get(ship_col, 0.0),
            logi
        )
        makespan_days = float(timeline["t_end_days"].max())
        info = coverage_score((alloc_edit if "ed_alloc" in st.session_state else alloc)[(alloc_edit if "ed_alloc" in st.session_state else alloc)["scenario"] == scen_name],
                               cov_edit if "ed_cov" in st.session_state else cov,
                               props)
        risk = risk_score(srow.to_dict(), logi, scen_name)
        hot_hr = hotcell_load(tech_edit if "ed_tech" in st.session_state else tech,
                               alloc_edit if "ed_alloc" in st.session_state else alloc,
                               eff, scen_name)
        obj = compute_objectives(w_row, info, makespan_days, hot_hr, risk)

        st.subheader("KPIs")
        st.dataframe(pd.DataFrame([{ "scenario": scen_name, "makespan_days": makespan_days, "info_score": info, "risk_score": risk, "hotcell_hours": hot_hr, **obj }]), use_container_width=True)

        st.subheader("Timeline (etapas)")
        st.dataframe(timeline, use_container_width=True)

        st.subheader("Gantt (simple)")
        fig, ax = plt.subplots(figsize=(9, 0.6 * max(1, len(timeline)) + 1))
        y = np.arange(len(timeline))[::-1]
        for i, r in enumerate(timeline.itertuples(index=False)):
            width = getattr(r, "t_end_days") - getattr(r, "t_start_days")
            left = getattr(r, "t_start_days")
            ax.barh(y[i], width, left=left)
        ax.set_yticks(y)
        ax.set_yticklabels(timeline["stage"])
        ax.set_xlabel("Días")
        ax.set_title(f"Escenario {scen_name}: timeline por etapa")
        st.pyplot(fig)

        st.subheader("Cuellos de botella (por tiempo)")
        tech_sum_f = tech_sum.replace([np.inf, -np.inf], np.nan).dropna(subset=["days_needed"]).sort_values("days_needed", ascending=False)
        st.dataframe(tech_sum_f.head(12), use_container_width=True)

        st.subheader("Cuellos de botella (por utilización)")
        st.dataframe(tech_sum.sort_values("utilization_pct_day", ascending=False).head(12), use_container_width=True)

        st.subheader("Resumen por técnica/lab")
        st.dataframe(tech_sum, use_container_width=True)

        results.append({
            "scenario": scen_name, "makespan_days": makespan_days, "info_score": info,
            "risk_score": risk, "hotcell_hours": hot_hr, **obj
        })

# Ranking multi-escenario
if results:
    kpis = pd.DataFrame(results).sort_values("utility", ascending=False)
    st.download_button("Descargar KPIs (CSV)", kpis.to_csv(index=False).encode(), "kpis.csv", "text/csv")

st.info("Edita cualquier tabla arriba: cada variable tiene su casilla. Puedes añadir celdas por tipología en el panel lateral y recalcular.")
