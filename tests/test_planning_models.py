from __future__ import annotations

import unittest

from app.domain.models import (
    CellAdjacency,
    Escenario,
    HotCell,
    HotCellType,
    Laboratorio,
    LogisticaNormativa,
    TechniqueCapability,
    TechniqueType,
    Workflow,
    WorkflowStep,
)
from app.engine.assign import assign_samples
from app.engine.sim import simulate


def build_mec_lab(capacidad: int) -> Laboratorio:
    cell = HotCell(
        id="CELL-MEC",
        nombre="Mecánica",
        tipo_funcional=HotCellType.MECANICA,
        capacidad_concurrente=capacidad,
        tecnicas=[
            TechniqueCapability(
                technique=TechniqueType.TENSION,
                setup_horas_operador=0.5,
                run_horas_unattended=1.0,
                teardown_horas_operador=0.25,
            )
        ],
    )
    return Laboratorio(id=f"LAB-MEC-{capacidad}", nombre="Lab Mec", pais="ES", hot_cells=[cell])


def build_two_step_lab(has_esclusa: bool) -> Laboratorio:
    recepcion = HotCell(
        id="REC",
        nombre="Recepción",
        tipo_funcional=HotCellType.RECEPCION,
        capacidad_concurrente=1,
        conectada_por_esclusas=has_esclusa,
        adyacencias=[CellAdjacency(cell_id="MEC", penalizacion_horas_transferencia=0.0)]
        if has_esclusa
        else [],
    )
    mecanica = HotCell(
        id="MEC",
        nombre="Mecánica",
        tipo_funcional=HotCellType.MECANICA,
        capacidad_concurrente=1,
        tecnicas=[
            TechniqueCapability(
                technique=TechniqueType.TENSION,
                setup_horas_operador=0.5,
                run_horas_unattended=1.0,
                teardown_horas_operador=0.25,
            )
        ],
    )
    return Laboratorio(
        id=f"LAB-CONN-{int(has_esclusa)}",
        nombre="Lab Conectividad",
        pais="ES",
        hot_cells=[recepcion, mecanica],
        logistica=LogisticaNormativa(envio_max_muestras_por_tanda=10),
    )


def build_simple_workflow() -> Workflow:
    step = WorkflowStep(
        orden=1,
        tecnica=TechniqueType.TENSION,
        celda_requerida_tipo=HotCellType.MECANICA,
    )
    return Workflow(id="WF-MEC", nombre="WF Mecánica", steps=[step])


def build_two_step_workflow() -> Workflow:
    return Workflow(
        id="WF-2",
        nombre="Recepción + Mecánica",
        steps=[
            WorkflowStep(
                orden=1,
                operacion="recepcion",
                celda_requerida_tipo=HotCellType.RECEPCION,
            ),
            WorkflowStep(
                orden=2,
                tecnica=TechniqueType.TENSION,
                celda_requerida_tipo=HotCellType.MECANICA,
            ),
        ],
    )


class PlanningModelTests(unittest.TestCase):
    def test_simulation_reflects_capacity_changes(self):
        escenario = Escenario(
            id="ESC-SIM",
            nombre="Sim cap",
            total_muestras=6,
            workflow_id="WF-MEC",
        )
        wf = build_simple_workflow()
        sim_cap1 = simulate(escenario, [build_mec_lab(1)], [wf], seed=123)
        sim_cap2 = simulate(escenario, [build_mec_lab(2)], [wf], seed=123)
        self.assertGreater(sim_cap1.kpis.makespan_h, sim_cap2.kpis.makespan_h)

    def test_esclusa_reduces_transfer_penalty(self):
        escenario = Escenario(
            id="ESC-CONN",
            nombre="Conectividad",
            total_muestras=20,
            workflow_id="WF-2",
        )
        wf = build_two_step_workflow()
        assignment_no = assign_samples(escenario, [build_two_step_lab(False)], [wf])
        assignment_yes = assign_samples(escenario, [build_two_step_lab(True)], [wf])
        step2_no = next(step for step in assignment_no.steps if step.step.orden == 2)
        step2_yes = next(step for step in assignment_yes.steps if step.step.orden == 2)
        penalty_no = step2_no.labs[0].penalizacion_transferencia_horas
        penalty_yes = step2_yes.labs[0].penalizacion_transferencia_horas
        self.assertGreater(penalty_no, penalty_yes)
        self.assertTrue(step2_yes.labs[0].utiliza_esclusa)

    def test_envio_limits_increase_tandas(self):
        escenario = Escenario(
            id="ESC-TANDAS",
            nombre="Tandas",
            total_muestras=25,
            workflow_id="WF-MEC",
        )
        wf = build_simple_workflow()
        lab = build_mec_lab(1)
        lab.logistica = LogisticaNormativa(envio_max_muestras_por_tanda=10)
        assignment = assign_samples(escenario, [lab], [wf])
        tandas = assignment.tandas_por_lab[lab.id]
        self.assertEqual(tandas, 3)


if __name__ == "__main__":
    unittest.main()
