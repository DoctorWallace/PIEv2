from __future__ import annotations

import unittest

from app.engine.scheduler_fcfs import (
    LabGraph,
    Ruta,
    ScenarioDef,
    StationDef,
    planificar_fcfs,
)


class DeterministicSchedulerTests(unittest.TestCase):
    def test_fcfs_respects_unit_capacity(self):
        lab = LabGraph(
            lab_id="LAB",
            estaciones={
                "Preparacion": StationDef(nombre="Preparacion", n_celdas=1, xy=(0.0, 0.0)),
                "Ensayo": StationDef(nombre="Ensayo", n_celdas=1, xy=(2.0, 0.0)),
            },
        )
        ruta = Ruta(tipo_muestra="Tension", pasos=["Preparacion", "Ensayo"])
        escenario = ScenarioDef(nombre="Demo", lotes={"Tension": 2}, rutas={"Tension": ruta})
        duraciones = {"Preparacion": {"default": 1.0}, "Ensayo": {"default": 2.0}}

        result = planificar_fcfs(lab, escenario, duraciones)

        self.assertEqual(len(result.eventos), 4)
        self.assertAlmostEqual(result.makespan_h, 5.0)
        self.assertEqual(result.eventos[0].paso, "Preparacion")
        self.assertEqual(result.eventos[1].paso, "Preparacion")
        self.assertEqual(result.eventos[2].paso, "Ensayo")
        self.assertEqual(result.eventos[3].paso, "Ensayo")
        self.assertAlmostEqual(result.eventos[0].inicio_h, 0.0)
        self.assertAlmostEqual(result.eventos[-1].fin_h, 5.0)
        self.assertAlmostEqual(result.uso_por_instancia["Preparacion#1"], 2.0)
        self.assertAlmostEqual(result.uso_por_instancia["Ensayo#1"], 4.0)
        self.assertEqual(len(result.asignaciones), len(result.eventos))

    def test_fcfs_applies_transfer_time(self):
        lab = LabGraph(
            lab_id="LAB",
            estaciones={
                "A": StationDef(nombre="A", n_celdas=1, xy=(0.0, 0.0)),
                "B": StationDef(nombre="B", n_celdas=1, xy=(2.0, 0.0)),
            },
            traslados={("A", "B"): 1.5},
        )
        ruta = Ruta(tipo_muestra="X", pasos=["A", "B"])
        escenario = ScenarioDef(nombre="Demo", lotes={"X": 1}, rutas={"X": ruta})
        duraciones = {"A": {"default": 1.0}, "B": {"default": 1.0}}

        result = planificar_fcfs(lab, escenario, duraciones, t_transfer=0.0)

        self.assertEqual(len(result.eventos), 2)
        paso_a, paso_b = result.eventos
        self.assertAlmostEqual(paso_a.inicio_h, 0.0)
        # Transfer time of 1.5h should delay the second step.
        self.assertAlmostEqual(paso_b.inicio_h, 1.0 + 1.5)
        self.assertAlmostEqual(result.makespan_h, paso_b.fin_h)


if __name__ == "__main__":
    unittest.main()
