"""Default duration catalog extracted from Tabla 14 + encuesta.

All values are indicative and should be overridden per lab/hot cell when
specific data is available. The defaults are intentionally conservative so the
planner exposes bottlenecks early in the modeling phase.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

from app.domain.models import TechniqueType

# Technique defaults (hours) -----------------------------------------------


DEFAULT_TECHNIQUE_DURATIONS: Dict[TechniqueType, Dict[str, Any]] = {
    TechniqueType.TENSION: {
        "setup_h": 0.5,  # Tracción sub-size a RT ~0.5 h/test
        "run_h": 0.25,
        "teardown_h": 0.0,
        "comentarios": "Basado en Tabla 14: tracción sub-size RT.",
    },
    TechniqueType.FATIGA: {
        "setup_h": 24.0,  # 1 día de setup
        "run_h": 72.0,  # múltiples días unattended por campaña
        "teardown_h": 12.0,  # 0.5 día retirada
        "unattended_min_dias": 3.0,
        "comentarios": "Fatiga LCF/HCF: campañas de días-semanas, setup 1 d + 0.5 d retirada.",
    },
    TechniqueType.TENACIDAD: {
        "setup_h": 8.0,
        "run_h": 8.0,
        "teardown_h": 2.0,
        "comentarios": "Tenacidad incluye pre-fisura; ~1 jornada/muestra.",
    },
    TechniqueType.FCG: {
        "setup_h": 6.0,
        "run_h": 48.0,
        "teardown_h": 2.0,
        "comentarios": "Crecimiento de grieta: similar a fatiga acelerada.",
    },
    TechniqueType.CHARPY: {
        "setup_h": 2.0,
        "run_h": 0.5,
        "teardown_h": 0.5,
        "tests_por_dia": {"min": 2, "max": 10},
        "comentarios": "Tabla 14: Charpy instrumentado 2–10 tests/día.",
    },
    TechniqueType.MICROSCOPIA: {
        "setup_h": 0.5,
        "run_h": 6.0,
        "teardown_h": 0.5,
        "comentarios": "Incluye SEM/EDS + mapping (medio día) y EBSD (noche).",
    },
    TechniqueType.OTROS: {
        "setup_h": 1.0,
        "run_h": 2.0,
        "teardown_h": 0.5,
        "comentarios": "Valor neutro para técnicas no catalogadas.",
    },
}


# Operation defaults --------------------------------------------------------


DEFAULT_OPERATION_DURATIONS: Dict[str, Dict[str, Any]] = {
    "inspeccion_visual": {
        "setup_h": 0.5,
        "run_h": 2.0,
        "comentarios": "Inspección visual + tasa en superficie a la llegada.",
    },
    "reconocimiento_radiologico": {
        "setup_h": 0.5,
        "run_h": 3.0,
        "comentarios": "Reconocimiento radiológico interno/contaminación.",
    },
    "limpieza_ultrasonica": {
        "run_h": 1.0,
        "teardown_h": 0.25,
        "comentarios": "0.5–2 h por Tabla 14.",
    },
    "pickling_quimico": {
        "setup_h": 4.0,
        "run_h": 12.0,
        "batch_size": 8,
        "comentarios": "0.5 día a varios días por campaña.",
    },
    "electropulido": {
        "setup_h": 0.5,
        "run_h": 0.1,
        "teardown_h": 0.25,
        "comentarios": "Segundos-minutos; domina logística química.",
    },
    "corte_hilo_diamantado": {
        "setup_h": 1.0,
        "run_h": 6.0,
        "teardown_h": 0.5,
        "comentarios": "Horas; hasta 25 h en extremos.",
    },
    "corte_disco_abrasivo": {
        "setup_h": 4.0,
        "run_h": 4.0,
        "teardown_h": 2.0,
        "comentarios": "Bloques de medio día, domina limpieza y viruta.",
    },
    "edm_blank_ct": {
        "setup_h": 8.0,
        "run_h": 1.0,
        "teardown_h": 1.0,
        "batch_size": 4,
        "comentarios": "Erosión ~1 h; campaña de días para montaje/limpieza.",
    },
    "pulido_vibratorio": {
        "setup_h": 1.0,
        "run_h": 16.0,
        "comentarios": "10–20 h run uninterrupted.",
    },
    "ataque_quimico": {
        "setup_h": 2.0,
        "run_h": 4.0,
        "comentarios": "Ataque corto; domina logística.",
    },
    "small_punch_test": {
        "setup_h": 0.5,
        "run_h": 1.0,
        "comentarios": "Similar a tracción + 30 min extra.",
    },
    "nanoindentacion": {
        "setup_h": 0.5,
        "run_h": 1.0,
        "comentarios": "Mapas ~1 h/muestra; operable semi-blindado.",
    },
    "fib_lamella": {
        "setup_h": 0.5,
        "run_h": 3.0,
        "comentarios": "FIB Lamella: 2–4 h por sitio.",
    },
    "barrido_optico": {
        "setup_h": 0.25,
        "run_h": 1.0,
        "comentarios": "Barrido óptico ~1 h/muestra.",
    },
    "sem_eds": {
        "setup_h": 0.5,
        "run_h": 4.0,
        "teardown_h": 0.5,
        "comentarios": "SEM/EDS + mapping: medio día.",
    },
    "ebsd": {
        "setup_h": 0.5,
        "run_h": 8.0,
        "comentarios": "EBSD suele ejecutarse durante la noche.",
    },
    "cierre_diario": {
        "setup_h": 0.5,
        "run_h": 0.0,
        "teardown_h": 1.0,
        "comentarios": "Cierre diario (orden, registros, limpieza) 1–2 h.",
    },
    "embalado_archivo": {
        "setup_h": 0.25,
        "run_h": 1.0,
        "comentarios": "Embalado + archivo restos ≈1 h por lote.",
    },
    "preparar_envio": {
        "setup_h": 8.0,
        "run_h": 16.0,
        "comentarios": "Coordinación de envío: días/semanas según decaimiento.",
    },
    "documentacion_cierre": {
        "setup_h": 2.0,
        "run_h": 8.0,
        "comentarios": "Documentación de cierre rutinaria horas-1 día.",
    },
    "desempaquetado_especial": {
        "setup_h": 8.0,
        "run_h": 80.0,  # 1–2 semanas cuando hay cápsulas especiales
        "comentarios": "Sección 4.1: repaletizado/cápsulas especiales.",
    },
}


def get_default_technique_duration(
    technique: TechniqueType,
) -> Dict[str, Any]:
    """Return a copy of the default technique durations."""

    return deepcopy(DEFAULT_TECHNIQUE_DURATIONS.get(technique, {}))


def get_default_operation_duration(name: str) -> Dict[str, Any]:
    """Return a copy of the default operation duration entry."""

    return deepcopy(DEFAULT_OPERATION_DURATIONS.get(name, {}))


__all__ = [
    "DEFAULT_TECHNIQUE_DURATIONS",
    "DEFAULT_OPERATION_DURATIONS",
    "get_default_technique_duration",
    "get_default_operation_duration",
]
