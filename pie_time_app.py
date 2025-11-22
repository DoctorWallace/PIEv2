# pie_time_app.py
# Streamlit UI para cálculo de tiempos PIE (rutas, lotes, desatención, KPIs y exportación CSV)
# Archivo único y autocontenido.

from dataclasses import dataclass
from math import ceil
from typing import Dict, List, Iterable, Optional
import pandas as pd
import streamlit as st
import io


# ==========================
# Núcleo de datos y cálculo
# ==========================
@dataclass(frozen=True)
class Technique:
    tech_id: str
    technique: str
    category: str
    stage: str
    duration_hr: float
    setup_hr: float
    hotcell: int
    notes: str = ""


# Tabla base (exactamente como proporcionaste)
TECHS: Dict[str, Technique] = {
    "recv_docs":      Technique("recv_docs","Recepción / verificación documental","Logistics","1. Manejo inicial",3.0,0.25,0,"Papeleo y verificación previa; fuera de celda."),
    "rad_check":      Technique("rad_check","Control radiológico inicial","Handling","1. Manejo inicial",1.0,0.50,1,"Barrido tasas de dosis/contaminación; en celda."),
    "unpack_cell":    Technique("unpack_cell","Desembalaje en hot cell","Handling","1. Manejo inicial",1.5,0.50,1,"Apertura blindada + colocación en útiles."),
    "dim_metrology":  Technique("dim_metrology","Metrología dimensional","Handling","1. Manejo inicial",0.5,0.25,1,"Óptica/útiles remotos."),
    "decon_surface":  Technique("decon_surface","Descontaminación superficial","Handling","1. Manejo inicial",1.0,0.25,1,"Chequeo y limpieza ligera post-Na."),
    "visual_photo":   Technique("visual_photo","Inspección visual/foto","Handling","1. Manejo inicial",1.0,0.25,1,"Estado, marcas, posición, fotografía."),
    "cut_wire":       Technique("cut_wire","Hilo diamantado","Machining","2. Seccionado",1.5,0.50,1,"Corte preciso; tolerancias finas."),
    "cut_disc":       Technique("cut_disc","Disco abrasivo","Machining","2. Seccionado",0.5,0.50,1,"Ruta rápida típica; casos finos pueden alargarse."),
    "cut_edm":        Technique("cut_edm","Electroerosión (EDM)","Machining","2. Seccionado",1.5,0.50,1,"Alternativa según geometría/material."),
    "grind_polish":   Technique("grind_polish","Lijado/pulido manual/semi-auto","Metallography","3. Preparación metalográfica",3.0,0.50,1,"Secuencia SiC + paños; en celda."),
    "electropolish":  Technique("electropolish","Electropulido","Metallography","3. Preparación metalográfica",0.5,0.25,1,"Para superficies libres de deformación."),
    "vibropolish":    Technique("vibropolish","Pulido vibratorio","Metallography","3. Preparación metalográfica",8.0,0.25,1,"Mayormente desatendido; en celda."),
    "pips_bulk":      Technique("pips_bulk","PIPS (ion milling desde bulk)","Metallography","3. Preparación metalográfica",4.0,0.50,1,"Adelgazado iónico; en celda."),
    "chemical_etch":  Technique("chemical_etch","Ataque químico","Metallography","3. Preparación metalográfica",0.25,0.25,1,"Revela microestructura; en celda."),
    "tensile_rt":     Technique("tensile_rt","Tracción RT","Mechanical","4. Ensayos mecánicos",0.5,0.50,1,"Incluye montaje/alineado; en celda."),
    "tensile_ht":     Technique("tensile_ht","Tracción alta T","Mechanical","4. Ensayos mecánicos",3.0,0.50,1,"≈3 h + transitorios térmicos (~+1 h total si aplica)."),
    "fracture_ct_rt": Technique("fracture_ct_rt","Tenacidad (CT) RT","Mechanical","4. Ensayos mecánicos",0.75,0.50,1,"Pre-crack/ajustes según norma; en celda."),
    "charpy_rt":      Technique("charpy_rt","Charpy RT (1 T)","Mechanical","4. Ensayos mecánicos",0.25,0.25,1,"~10 min por probeta; incluye manipulación."),
    "lcf_example":    Technique("lcf_example","LCF (ejemplo)","Mechanical","4. Ensayos mecánicos",4.0,0.50,1,"Depende de amplitud/criterio de fallo; en celda."),
    "mo_fracture":    Technique("mo_fracture","Microscopía óptica – fractura","Microstructure","5. Análisis microestructural",0.5,0.25,0,"Barrido + fotos de superficie de fractura."),
    "mo_micro":       Technique("mo_micro","Microscopía óptica – microestructura","Microstructure","5. Análisis microestructural",1.0,0.25,0,"Tras ataque; campo amplio."),
    "sem_eds":        Technique("sem_eds","SEM + EDS","Microstructure","5. Análisis microestructural",0.75,0.25,0,"Imágenes + espectros/mapas; fuera de celda con cápsulas."),
    "ebsd":           Technique("ebsd","EBSD","Microstructure","5. Análisis microestructural",1.5,0.25,0,"Duración por área típica."),
    "fib_lamella":    Technique("fib_lamella","FIB – extracción lamela TEM","Microstructure","5. Análisis microestructural",1.75,0.50,0,"Lift-out sitio-específico; requiere cápsula/jaula."),
    "tem_basic":      Technique("tem_basic","TEM (por lamela) – básico","Microstructure","5. Análisis microestructural",1.5,0.25,0,"Imágenes + SAED (+EDS si aplica)."),
    "waste_clean":    Technique("waste_clean","Limpieza / gestión de residuos","Handling","6. Cierre y gestión",1.5,0.25,1,"Sólidos/líquidos; etiquetado en celda."),
    "data_mgmt":      Technique("data_mgmt","Gestión de datos","Logistics","6. Cierre y gestión",2.0,0.25,0,"Volcado, backup, metadatos/LIMS."),
    "repack_archive": Technique("repack_archive","Reempaque / archivo / envío","Logistics","6. Cierre y gestión",0.75,0.25,0,"Según destino; embalaje fuera de celda."),
    "admin_docs":     Technique("admin_docs","Documentación administrativa","Logistics","6. Cierre y gestión",0.25,0.10,0,"Registro por muestra en LIMS."),
}


STAGE_ORDER = [
    "1. Manejo inicial",
    "2. Seccionado", 
    "3. Preparación metalográfica",
    "4. Ensayos mecánicos",
    "5. Análisis microestructural",
    "6. Cierre y gestión"
]


# ==========================
# Motor de cálculo
# ==========================
@dataclass
class RunParams:
    n_samples: int = 1
    batch_size: Dict[str, int] = None
    unattended_frac: Dict[str, float] = None

    def __post_init__(self):
        if self.batch_size is None:
            self.batch_size = {}
        if self.unattended_frac is None:
            self.unattended_frac = {}


@dataclass
class TaskResult:
    tech_id: str
    n_batches: int
    calendar_hr: float
    hotcell_hr: float
    operator_hr: float


@dataclass
class RouteTotals:
    route: List[str]
    n_samples: int
    per_task: List[TaskResult]
    total_calendar_hr: float
    total_hotcell_hr: float
    total_operator_hr: float


def _batched_cycles(n_items: int, batch_size: int) -> int:
    return ceil(n_items / max(1, batch_size))


def _calc_task_times(tech: Technique, n_items: int, batch_sz: int, unattended: float) -> TaskResult:
    cycles = _batched_cycles(n_items, batch_sz)
    calendar = cycles * (tech.setup_hr + tech.duration_hr)
    hotcell = calendar if tech.hotcell else 0.0
    u = min(max(unattended, 0.0), 1.0)
    operator = calendar * (1.0 - u)
    return TaskResult(tech_id=tech.tech_id, n_batches=cycles,
                      calendar_hr=calendar, hotcell_hr=hotcell, operator_hr=operator)


def compute_route_times(route: Iterable[str], params: Optional[RunParams] = None) -> RouteTotals:
    if params is None:
        params = RunParams()

    results: List[TaskResult] = []
    for tid in route:
        tech = TECHS[tid]
        bsz = params.batch_size.get(tid, 1)
        ufr = params.unattended_frac.get(tid, 0.0)
        res = _calc_task_times(tech, params.n_samples, bsz, ufr)
        results.append(res)

    tot_cal = sum(r.calendar_hr for r in results)
    tot_hot = sum(r.hotcell_hr for r in results)
    tot_opr = sum(r.operator_hr for r in results)
    return RouteTotals(route=list(route), n_samples=params.n_samples, per_task=results,
                       total_calendar_hr=tot_cal, total_hotcell_hr=tot_hot, total_operator_hr=tot_opr)


def kpi_hotcell_fraction(totals: RouteTotals) -> float:
    return 0.0 if totals.total_calendar_hr == 0 else totals.total_hotcell_hr / totals.total_calendar_hr


def kpi_operator_fraction(totals: RouteTotals) -> float:
    return 0.0 if totals.total_calendar_hr == 0 else totals.total_operator_hr / totals.total_calendar_hr


def estimate_cells_needed(totals: RouteTotals, avail_hr_per_cell: float) -> float:
    if avail_hr_per_cell <= 0:
        return float("inf")
    return totals.total_hotcell_hr / avail_hr_per_cell


# ==========================
# Funciones auxiliares
# ==========================
def get_techniques_by_stage() -> Dict[str, List[Technique]]:
    stages = {}
    for tech in TECHS.values():
        if tech.stage not in stages:
            stages[tech.stage] = []
        stages[tech.stage].append(tech)
    return stages


def get_default_batch_sizes() -> Dict[str, int]:
    return {
        "vibropolish": 6,
        "grind_polish": 3,
        "tensile_rt": 2,
        "charpy_rt": 5,
        "cut_disc": 2,
        "cut_wire": 1,
    }


def get_default_unattended_fractions() -> Dict[str, float]:
    return {
        "vibropolish": 0.85,
        "pips_bulk": 0.70,
        "tensile_ht": 0.60,
        "lcf_example": 0.50,
    }


# ==========================
# Interfaz Streamlit
# ==========================
def main():
    st.set_page_config(
        page_title="PIE Time Calculator",
        page_icon="⏱️",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Título principal
    st.title("⏱️ PIE Time Calculator")
    st.markdown("**Motor de cálculo de tiempos para análisis de muestras radiactivas**")
    st.markdown("---")
    
    # Sidebar para parámetros
    with st.sidebar:
        st.header("🔧 Parámetros de Cálculo")
        
        # Número de muestras
        n_samples = st.number_input(
            "Número de Muestras",
            min_value=1,
            max_value=1000,
            value=12,
            help="Cantidad de muestras a procesar"
        )
        
        # Horas disponibles por celda
        avail_hours = st.number_input(
            "Horas Disponibles por Celda (año)",
            min_value=100.0,
            max_value=8760.0,
            value=1200.0,
            step=100.0,
            help="Ejemplo: 6 h/día × 200 días = 1200 h/año"
        )
        
        st.markdown("---")
        
        # Parámetros de lote
        st.subheader("📦 Tamaños de Lote")
        batch_sizes = {}
        default_batches = get_default_batch_sizes()
        
        for tech_id, default_size in default_batches.items():
            if tech_id in TECHS:
                batch_sizes[tech_id] = st.number_input(
                    f"{TECHS[tech_id].technique}",
                    min_value=1,
                    max_value=50,
                    value=default_size,
                    key=f"batch_{tech_id}"
                )
        
        st.markdown("---")
        
        # Parámetros de desatención
        st.subheader("🤖 Fracciones Desatendidas")
        unattended_frac = {}
        default_unattended = get_default_unattended_fractions()
        
        for tech_id, default_frac in default_unattended.items():
            if tech_id in TECHS:
                unattended_frac[tech_id] = st.slider(
                    f"{TECHS[tech_id].technique}",
                    min_value=0.0,
                    max_value=1.0,
                    value=default_frac,
                    step=0.05,
                    format="%.2f",
                    key=f"unattended_{tech_id}"
                )
    
    # Contenido principal
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("🛤️ Constructor de Rutas")
        
        # Obtener técnicas por etapa
        stages = get_techniques_by_stage()
        selected_techniques = []
        
        # Preset de ruta estándar
        col_preset1, col_preset2 = st.columns(2)
        with col_preset1:
            if st.button("📋 Cargar Ruta Básica", help="Carga una ruta típica de análisis"):
                # Ruta básica: manejo inicial + corte + charpy + cierre
                st.session_state.preset_route = [
                    "recv_docs", "rad_check", "unpack_cell", "dim_metrology", 
                    "cut_disc", "charpy_rt", "waste_clean", "data_mgmt"
                ]
                st.rerun()
        
        with col_preset2:
            if st.button("📋 Cargar Ruta Completa", help="Carga una ruta completa de análisis"):
                # Ruta completa con todas las etapas
                st.session_state.preset_route = [
                    "recv_docs", "rad_check", "unpack_cell", "dim_metrology", "decon_surface", "visual_photo",
                    "cut_disc", "grind_polish", "vibropolish", "chemical_etch",
                    "tensile_rt", "charpy_rt", "mo_micro", "sem_eds",
                    "waste_clean", "data_mgmt", "repack_archive", "admin_docs"
                ]
                st.rerun()
        
        # Aplicar preset si existe
        if hasattr(st.session_state, 'preset_route'):
            selected_techniques = st.session_state.preset_route
            delattr(st.session_state, 'preset_route')
        
        # Mostrar selección por etapas
        for stage in STAGE_ORDER:
            if stage in stages:
                st.subheader(f"**{stage}**")
                
                # Crear columnas para las técnicas
                cols = st.columns(2)
                for i, tech in enumerate(stages[stage]):
                    col_idx = i % 2
                    with cols[col_idx]:
                        # Marcar por defecto si está en preset
                        default_value = tech.tech_id in selected_techniques if hasattr(st.session_state, 'preset_route') else False
                        
                        if st.checkbox(
                            f"{tech.tech_id}: {tech.technique}",
                            value=default_value,
                            key=f"tech_{tech.tech_id}",
                            help=f"{'🔴 Hot Cell' if tech.hotcell else '🟢 Fuera de celda'} | {tech.duration_hr}h + {tech.setup_hr}h setup"
                        ):
                            selected_techniques.append(tech.tech_id)
        
        # Mostrar ruta seleccionada
        if selected_techniques:
            st.subheader("📋 Ruta Seleccionada")
            route_text = " → ".join(selected_techniques)
            st.code(route_text)
        else:
            st.warning("⚠️ Selecciona al menos una técnica para continuar")
            return
    
    with col2:
        st.header("📊 KPIs Principales")
        
        if selected_techniques:
            # Crear parámetros
            params = RunParams(
                n_samples=n_samples,
                batch_size=batch_sizes,
                unattended_frac=unattended_frac
            )
            
            # Calcular resultados
            results = compute_route_times(selected_techniques, params)
            
            # Mostrar KPIs
            col2_1, col2_2 = st.columns(2)
            
            with col2_1:
                st.metric("Total Calendario", f"{results.total_calendar_hr:.1f}h")
                st.metric("Hot Cell", f"{results.total_hotcell_hr:.1f}h")
                st.metric("Operador", f"{results.total_operator_hr:.1f}h")
            
            with col2_2:
                hotcell_pct = kpi_hotcell_fraction(results) * 100
                operator_pct = kpi_operator_fraction(results) * 100
                cells_needed = estimate_cells_needed(results, avail_hours)
                
                st.metric("Fracción Hot Cell", f"{hotcell_pct:.1f}%")
                st.metric("Fracción Operador", f"{operator_pct:.1f}%")
                st.metric("Celdas Necesarias", f"{cells_needed:.2f}")
    
    # Tabla de resultados detallados
    if selected_techniques:
        st.header("📋 Resultados Detallados por Técnica")
        
        # Crear DataFrame
        data = []
        for task in results.per_task:
            tech = TECHS[task.tech_id]
            data.append({
                "Técnica": task.tech_id,
                "Nombre": tech.technique,
                "Etapa": tech.stage,
                "Lotes": task.n_batches,
                "Calendario (h)": round(task.calendar_hr, 2),
                "Hot Cell (h)": round(task.hotcell_hr, 2),
                "Operador (h)": round(task.operator_hr, 2),
                "Lote": batch_sizes.get(task.tech_id, 1),
                "Desatendida": f"{unattended_frac.get(task.tech_id, 0.0):.2f}",
                "Hot Cell": "🔴" if tech.hotcell else "🟢"
            })
        
        df = pd.DataFrame(data)
        
        # Mostrar tabla
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )
        
        # Sumario por etapa
        st.subheader("📊 Sumario por Etapa")
        
        # Agrupar resultados por etapa
        stage_summary = {}
        for task in results.per_task:
            tech = TECHS[task.tech_id]
            stage = tech.stage
            if stage not in stage_summary:
                stage_summary[stage] = {
                    'calendar_hr': 0,
                    'hotcell_hr': 0,
                    'operator_hr': 0,
                    'techniques': []
                }
            stage_summary[stage]['calendar_hr'] += task.calendar_hr
            stage_summary[stage]['hotcell_hr'] += task.hotcell_hr
            stage_summary[stage]['operator_hr'] += task.operator_hr
            stage_summary[stage]['techniques'].append(task.tech_id)
        
        # Mostrar sumario por etapa
        for stage in STAGE_ORDER:
            if stage in stage_summary:
                summary = stage_summary[stage]
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric(f"{stage}", f"{summary['calendar_hr']:.1f}h")
                with col2:
                    st.metric("Hot Cell", f"{summary['hotcell_hr']:.1f}h")
                with col3:
                    st.metric("Operador", f"{summary['operator_hr']:.1f}h")
                with col4:
                    st.text(f"({len(summary['techniques'])} técnicas)")
        
        # Totales
        st.subheader("📈 Totales Generales")
        col_tot1, col_tot2, col_tot3 = st.columns(3)
        
        with col_tot1:
            st.metric("Total Calendario", f"{results.total_calendar_hr:.2f}h")
        with col_tot2:
            st.metric("Total Hot Cell", f"{results.total_hotcell_hr:.2f}h")
        with col_tot3:
            st.metric("Total Operador", f"{results.total_operator_hr:.2f}h")
        
        # Exportación CSV
        st.header("💾 Exportación")
        
        # Crear CSV
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_data = csv_buffer.getvalue()
        
        col_exp1, col_exp2 = st.columns(2)
        
        with col_exp1:
            st.download_button(
                label="📥 Descargar CSV",
                data=csv_data,
                file_name=f"pie_calculo_tiempos_{n_samples}muestras.csv",
                mime="text/csv"
            )
        
        with col_exp2:
            # Mostrar resumen para copiar
            summary = f"""
RESUMEN DE CÁLCULO PIE
=====================
Muestras: {n_samples}
Técnicas: {len(selected_techniques)}
Total Calendario: {results.total_calendar_hr:.1f}h
Total Hot Cell: {results.total_hotcell_hr:.1f}h ({kpi_hotcell_fraction(results)*100:.1f}%)
Total Operador: {results.total_operator_hr:.1f}h ({kpi_operator_fraction(results)*100:.1f}%)
Celdas Necesarias: {estimate_cells_needed(results, avail_hours):.2f}
Eficiencia: {results.total_calendar_hr/n_samples:.1f}h/muestra
            """.strip()
            
            st.text_area("Resumen para Copiar", summary, height=150)
    
    # Información adicional
    with st.expander("ℹ️ Información del Motor"):
        st.markdown("""
        **Motor de Tiempos PIE** - Versión Streamlit
        
        **Características:**
        - ✅ Separación clara: calendario, hot-cell, operador
        - ✅ Soporte para lotes y técnicas desatendidas
        - ✅ KPIs automáticos y dimensionado de celdas
        - ✅ Exportación CSV y análisis detallado
        
        **Modelo de Cálculo:**
        - Cada técnica: `(setup + duración) × ciclos`
        - Ciclos: `⌈muestras / tamaño_lote⌉`
        - Hot-cell: tiempo total si `hotcell=1`, 0 si `hotcell=0`
        - Operador: `tiempo × (1 - fracción_desatendida)`
        
        **Técnicas Disponibles:** 26 técnicas en 6 etapas
        """)
    
    # Footer
    st.markdown("---")
    st.markdown("**PIE Time Calculator** - Motor de tiempos para análisis de muestras radiactivas")


if __name__ == "__main__":
    main()
