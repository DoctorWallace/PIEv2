"""Small visualization helpers for deterministic schedules."""

from __future__ import annotations

from typing import Dict, List, Tuple
import base64
import io
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

from .scheduler_fcfs import LabGraph, ScenarioDef, ScheduleEvent


def draw_lab_png(
    lab: LabGraph,
    escenario: ScenarioDef,
    ancho: float = 1.8,
    alto: float = 1.1,
    conexiones: Dict[Tuple[str, str], float] | None = None,
) -> bytes:
    """Render the lab layout with stations and arrows between them."""

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.set_aspect("equal")
    ax.axis("off")

    for key, station in lab.estaciones.items():
        x, y = station.xy
        rect = Rectangle((x, y), ancho, alto, fill=False, linewidth=1.5)
        ax.add_patch(rect)
        ax.text(
            x + ancho / 2,
            y + alto + 0.05,
            key,
            ha="center",
            va="bottom",
            fontsize=10,
        )

        n = max(1, station.n_celdas)
        cols = max(1, int(round(math.sqrt(n))))
        rows = max(1, math.ceil(n / cols))
        cell_side = 0.28
        margin_x = (ancho - cols * cell_side) / 2.0
        margin_y = (alto - rows * cell_side) / 2.0
        for idx in range(n):
            r = idx // cols
            c = idx % cols
            cx = x + margin_x + c * cell_side
            cy = y + margin_y + (rows - 1 - r) * cell_side
            ax.add_patch(
                Rectangle(
                    (cx, cy),
                    cell_side * 0.9,
                    cell_side * 0.9,
                    fill=False,
                    linewidth=1.0,
                )
            )

    conexiones = conexiones or getattr(lab, "traslados", {}) or {}
    dibujadas: set[Tuple[str, str]] = set()
    for (origen, destino), horas in conexiones.items():
        if origen not in lab.estaciones or destino not in lab.estaciones:
            continue
        llave = (origen, destino) if (origen, destino) not in dibujadas else None
        if llave is None:
            continue
        dibujadas.add((origen, destino))
        xa, ya = lab.estaciones[origen].xy
        xb, yb = lab.estaciones[destino].xy
        centro_a = (xa + ancho / 2, ya + alto / 2)
        centro_b = (xb + ancho / 2, yb + alto / 2)
        dx, dy = centro_b[0] - centro_a[0], centro_b[1] - centro_a[1]
        longitud = math.hypot(dx, dy) or 1.0
        ux, uy = dx / longitud, dy / longitud
        inicio = (
            centro_a[0] + ux * ancho * 0.45,
            centro_a[1] + uy * alto * 0.45,
        )
        fin = (centro_b[0] - ux * ancho * 0.45, centro_b[1] - uy * alto * 0.45)
        solidaria = horas <= 1e-3
        estilo = "-" if solidaria else "--"
        color = "#2f855a" if solidaria else "#6c757d"
        ax.add_patch(
            FancyArrowPatch(
                inicio,
                fin,
                arrowstyle="->",
                mutation_scale=10,
                linewidth=1.2,
                linestyle=estilo,
                color=color,
                alpha=0.9,
            )
        )
        if not solidaria:
            ax.text(
                (inicio[0] + fin[0]) / 2,
                (inicio[1] + fin[1]) / 2,
                f"{horas*60:.0f} min",
                ha="center",
                va="center",
                fontsize=7,
                color="#444",
                bbox=dict(boxstyle="round,pad=0.2", fc="#f8f9fa", ec="none", alpha=0.7),
            )

    aristas = set()
    for ruta in escenario.rutas.values():
        for origen, destino in zip(ruta.pasos[:-1], ruta.pasos[1:]):
            aristas.add((origen, destino))
    for origen, destino in aristas:
        if origen not in lab.estaciones or destino not in lab.estaciones:
            continue
        xa, ya = lab.estaciones[origen].xy
        xb, yb = lab.estaciones[destino].xy
        centro_a = (xa + ancho / 2, ya + alto / 2)
        centro_b = (xb + ancho / 2, yb + alto / 2)
        dx, dy = centro_b[0] - centro_a[0], centro_b[1] - centro_a[1]
        longitud = math.hypot(dx, dy) or 1.0
        ux, uy = dx / longitud, dy / longitud
        inicio = (
            centro_a[0] + ux * ancho * 0.45,
            centro_a[1] + uy * alto * 0.45,
        )
        fin = (centro_b[0] - ux * ancho * 0.45, centro_b[1] - uy * alto * 0.45)
        ax.add_patch(
            FancyArrowPatch(
                inicio,
                fin,
                arrowstyle="->",
                mutation_scale=12,
                linewidth=1.5,
                color="#444",
            )
        )

    buffer = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return buffer.getvalue()


def draw_gantt_png(eventos: List[ScheduleEvent]) -> bytes:
    """Render a Gantt-style chart per cell instance."""

    ordenados = sorted(eventos, key=lambda e: (e.instancia, e.inicio_h))
    instancias = sorted({e.instancia for e in ordenados})

    if not instancias:
        fig, ax = plt.subplots(figsize=(10, 3))
        ax.axis("off")
        ax.text(
            0.5,
            0.5,
            "Sin operaciones programadas",
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=12,
        )
        buffer = io.BytesIO()
        fig.tight_layout()
        fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
        plt.close(fig)
        return buffer.getvalue()

    ymap = {inst: idx for idx, inst in enumerate(instancias)}
    fig_height = max(4.0, 0.4 * len(instancias) + 1.0)
    fig, ax = plt.subplots(figsize=(12, fig_height))

    for evento in ordenados:
        y = ymap[evento.instancia]
        ax.broken_barh(
            [(evento.inicio_h, max(evento.proceso_h, 0.0))],
            (y - 0.4, 0.8),
            facecolors="#5B8FF9",
            edgecolors="#1D3A6E",
        )
        etiqueta = f"{evento.muestra} ({evento.paso})"
        ax.text(
            evento.inicio_h + max(evento.proceso_h, 0.0) / 2.0,
            y,
            etiqueta,
            ha="center",
            va="center",
            fontsize=7,
            color="white",
        )

    ax.set_yticks(list(ymap.values()))
    ax.set_yticklabels(instancias)
    ax.set_xlabel("Tiempo [h]")
    ax.set_ylabel("Celda")
    ax.set_title("Gantt por celda")
    ax.grid(True, axis="x", linestyle=":", alpha=0.6)

    buffer = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buffer, format="png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return buffer.getvalue()


def to_base64_png(data: bytes) -> str:
    """Encode PNG bytes for inline usage in templates."""

    return base64.b64encode(data).decode("ascii")


__all__ = ["draw_lab_png", "draw_gantt_png", "to_base64_png"]
