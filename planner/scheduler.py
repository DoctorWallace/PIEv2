"""
Módulo de programación optimizada con CP-SAT para el planificador PIE
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Any, Optional
from datetime import datetime, timedelta
from ortools.sat.python import cp_model
from .models import (
    Scenario, Weight, SampleBatch, ProcessPlan, ProcessStep, 
    Cell, Resource, Changeover, Transport, SchedulingResult, SampleSchedule
)


class PIEScheduler:
    """Programador optimizado para el sistema PIE"""
    
    def __init__(self):
        self.model = None
        self.solver = None
        self.variables = {}
        self.horizon = 365 * 24  # Horizonte en horas (1 año)
        
    def build_scheduling_model(self, scenario: Scenario, weight_set: Weight, 
                             sample_batches: List[SampleBatch], 
                             optimization_mode: str = 'suggested') -> cp_model.CpModel:
        """Construye el modelo de programación CP-SAT"""
        
        self.model = cp_model.CpModel()
        self.variables = {}
        
        # Obtener datos necesarios
        cells = Cell.objects.filter(is_active=True)
        resources = Resource.objects.filter(is_active=True)
        changeovers = Changeover.objects.all()
        transports = Transport.objects.all()
        
        # Variables de decisión principales
        # x[j,k,r] = 1 si la muestra j en el paso k se asigna al recurso r
        x = {}
        # S[j,k] = tiempo de inicio de la muestra j en el paso k
        S = {}
        # C[j,k] = tiempo de fin de la muestra j en el paso k
        C = {}
        # y[(j,k),(j',k')] = 1 si (j,k) precede a (j',k') en el mismo recurso
        y = {}
        
        # Crear variables para cada lote de muestras
        for batch in sample_batches:
            process_steps = ProcessStep.objects.filter(
                plan=batch.process_plan
            ).order_by('order')
            
            for step in process_steps:
                # Variables de asignación
                for resource in resources:
                    if resource.technique == step.technique:
                        x[(batch.id, step.id, resource.id)] = self.model.NewBoolVar(
                            f'x_{batch.id}_{step.id}_{resource.id}'
                        )
                
                # Variables de tiempo
                S[(batch.id, step.id)] = self.model.NewIntVar(
                    0, self.horizon, f'S_{batch.id}_{step.id}'
                )
                C[(batch.id, step.id)] = self.model.NewIntVar(
                    0, self.horizon, f'C_{batch.id}_{step.id}'
                )
        
        # Restricciones de asignación
        for batch in sample_batches:
            process_steps = ProcessStep.objects.filter(
                plan=batch.process_plan
            ).order_by('order')
            
            for step in process_steps:
                # Cada paso debe asignarse exactamente a un recurso
                available_resources = [
                    r for r in resources 
                    if r.technique == step.technique
                ]
                
                if available_resources:
                    self.model.Add(
                        sum(x.get((batch.id, step.id, r.id), 0) 
                            for r in available_resources) == 1
                    )
        
        # Restricciones de precedencia
        for batch in sample_batches:
            process_steps = ProcessStep.objects.filter(
                plan=batch.process_plan
            ).order_by('order')
            
            for i, step in enumerate(process_steps):
                if i > 0:
                    prev_step = process_steps[i-1]
                    # S[j,k+1] >= C[j,k] + transporte
                    transport_time = self._get_transport_time(
                        prev_step, step, transports
                    )
                    self.model.Add(
                        S[(batch.id, step.id)] >= 
                        C[(batch.id, prev_step.id)] + transport_time
                    )
        
        # Restricciones de no solapamiento por recurso
        for resource in resources:
            resource_tasks = []
            for batch in sample_batches:
                process_steps = ProcessStep.objects.filter(
                    plan=batch.process_plan,
                    technique=resource.technique
                )
                
                for step in process_steps:
                    if (batch.id, step.id, resource.id) in x:
                        # Crear intervalo para esta tarea
                        start_var = S[(batch.id, step.id)]
                        duration = self._get_processing_time(batch, step, resource)
                        end_var = C[(batch.id, step.id)]
                        
                        interval = self.model.NewIntervalVar(
                            start_var, duration, end_var,
                            f'interval_{batch.id}_{step.id}_{resource.id}'
                        )
                        resource_tasks.append(interval)
            
            # No solapamiento en el mismo recurso
            if len(resource_tasks) > 1:
                self.model.AddNoOverlap(resource_tasks)
        
        # Restricciones de capacidad (máquinas paralelas)
        for resource in resources:
            if resource.machines > 1:
                # Implementar lógica para máquinas paralelas
                self._add_parallel_machines_constraints(
                    resource, sample_batches, x, S, C
                )
        
        # Restricciones de cambio de configuración
        self._add_changeover_constraints(
            sample_batches, changeovers, x, S, C
        )
        
        # Objetivo multiobjetivo
        self._add_objective_function(
            scenario, weight_set, sample_batches, x, S, C
        )
        
        return self.model
    
    def _get_transport_time(self, from_step: ProcessStep, to_step: ProcessStep, 
                          transports: List[Transport]) -> int:
        """Calcula el tiempo de transporte entre pasos"""
        # Implementar lógica de transporte
        # Por ahora, tiempo fijo de 1 hora
        return 1
    
    def _get_processing_time(self, batch: SampleBatch, step: ProcessStep, 
                           resource: Resource) -> int:
        """Calcula el tiempo de procesamiento en horas"""
        base_time = step.technique.duration_hr
        setup_time = step.technique.setup_hr
        total_time = (batch.sample_count * base_time + setup_time) / resource.machines
        return int(total_time * 24)  # Convertir a horas
    
    def _add_parallel_machines_constraints(self, resource: Resource, 
                                         sample_batches: List[SampleBatch],
                                         x: Dict, S: Dict, C: Dict):
        """Añade restricciones para máquinas paralelas"""
        # Implementar lógica para máquinas paralelas
        pass
    
    def _add_changeover_constraints(self, sample_batches: List[SampleBatch],
                                   changeovers: List[Changeover],
                                   x: Dict, S: Dict, C: Dict):
        """Añade restricciones de cambio de configuración"""
        # Implementar lógica de changeover
        pass
    
    def _add_objective_function(self, scenario: Scenario, weight_set: Weight,
                               sample_batches: List[SampleBatch],
                               x: Dict, S: Dict, C: Dict):
        """Añade la función objetivo multiobjetivo"""
        # Minimizar makespan
        makespan = self.model.NewIntVar(0, self.horizon, 'makespan')
        
        for batch in sample_batches:
            process_steps = ProcessStep.objects.filter(
                plan=batch.process_plan
            ).order_by('order')
            
            for step in process_steps:
                self.model.Add(makespan >= C[(batch.id, step.id)])
        
        # Objetivo ponderado
        self.model.Minimize(makespan)
    
    def solve(self, time_limit_seconds: int = 60) -> Dict[str, Any]:
        """Resuelve el modelo de programación"""
        if not self.model:
            raise ValueError("Modelo no construido. Llame a build_scheduling_model primero.")
        
        self.solver = cp_model.CpSolver()
        self.solver.parameters.max_time_in_seconds = time_limit_seconds
        
        status = self.solver.Solve(self.model)
        
        if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
            return self._extract_solution()
        else:
            return {
                'status': 'INFEASIBLE' if status == cp_model.INFEASIBLE else 'UNKNOWN',
                'message': 'No se encontró solución factible'
            }
    
    def _extract_solution(self) -> Dict[str, Any]:
        """Extrae la solución del solver"""
        solution = {
            'status': 'OPTIMAL',
            'makespan': 0,
            'schedules': [],
            'utilization': {},
            'bottlenecks': []
        }
        
        # Extraer programación detallada
        for var_name, var in self.variables.items():
            if var_name.startswith('S_') and self.solver.Value(var) > 0:
                # Procesar variables de inicio
                pass
        
        return solution
    
    def create_scheduling_result(self, scenario: Scenario, weight_set: Weight,
                                sample_batches: List[SampleBatch],
                                optimization_mode: str = 'suggested') -> SchedulingResult:
        """Crea un resultado de programación en la base de datos"""
        
        # Construir y resolver modelo
        self.build_scheduling_model(scenario, weight_set, sample_batches, optimization_mode)
        solution = self.solve()
        
        if solution['status'] != 'OPTIMAL':
            raise ValueError(f"No se pudo resolver: {solution.get('message', 'Error desconocido')}")
        
        # Crear resultado
        result = SchedulingResult.objects.create(
            scenario=scenario,
            weight_set=weight_set,
            makespan_days=solution['makespan'] / 24,
            total_samples=sum(batch.sample_count for batch in sample_batches),
            total_hotcell_hours=self._calculate_hotcell_hours(sample_batches),
            avg_utilization=solution.get('avg_utilization', 0),
            info_score=self._calculate_info_score(scenario, sample_batches),
            risk_score=self._calculate_risk_score(scenario),
            utility=solution.get('utility', 0),
            solver_time_seconds=solution.get('solver_time', 0),
            optimization_mode=optimization_mode
        )
        
        # Asociar lotes de muestras
        result.sample_batches.set(sample_batches)
        
        # Crear programaciones detalladas
        self._create_sample_schedules(result, solution)
        
        return result
    
    def _calculate_hotcell_hours(self, sample_batches: List[SampleBatch]) -> float:
        """Calcula las horas totales de hot cell"""
        total_hours = 0
        for batch in sample_batches:
            process_steps = ProcessStep.objects.filter(plan=batch.process_plan)
            for step in process_steps:
                if step.technique.hotcell:
                    total_hours += batch.sample_count * step.technique.duration_hr
        return total_hours
    
    def _calculate_info_score(self, scenario: Scenario, sample_batches: List[SampleBatch]) -> float:
        """Calcula el puntaje de información"""
        # Implementar cálculo de información
        return 0.8  # Placeholder
    
    def _calculate_risk_score(self, scenario: Scenario) -> float:
        """Calcula el puntaje de riesgo"""
        return scenario.base_risk
    
    def _create_sample_schedules(self, result: SchedulingResult, solution: Dict):
        """Crea las programaciones detalladas de muestras"""
        # Implementar creación de programaciones
        pass


class SchedulingAnalyzer:
    """Analizador de resultados de programación"""
    
    @staticmethod
    def get_gantt_data(scheduling_result: SchedulingResult) -> List[Dict]:
        """Genera datos para diagrama de Gantt"""
        schedules = SampleSchedule.objects.filter(scheduling_result=scheduling_result)
        
        gantt_data = []
        for schedule in schedules:
            gantt_data.append({
                'task': f"{schedule.sample_batch.batch_id} - {schedule.process_step.technique.tech_id}",
                'start': schedule.start_time.isoformat(),
                'end': schedule.end_time.isoformat(),
                'resource': schedule.assigned_cell.name,
                'duration': (schedule.end_time - schedule.start_time).total_seconds() / 3600
            })
        
        return gantt_data
    
    @staticmethod
    def get_utilization_analysis(scheduling_result: SchedulingResult) -> Dict:
        """Analiza la utilización de recursos"""
        schedules = SampleSchedule.objects.filter(scheduling_result=scheduling_result)
        
        # Agrupar por celda
        cell_utilization = {}
        for schedule in schedules:
            cell_name = schedule.assigned_cell.name
            if cell_name not in cell_utilization:
                cell_utilization[cell_name] = {
                    'total_hours': 0,
                    'scheduled_hours': 0,
                    'utilization': 0
                }
            
            duration = (schedule.end_time - schedule.start_time).total_seconds() / 3600
            cell_utilization[cell_name]['scheduled_hours'] += duration
        
        # Calcular utilización
        for cell_name, data in cell_utilization.items():
            # Asumir 16 horas por día de disponibilidad
            total_available = 16 * scheduling_result.makespan_days
            data['total_hours'] = total_available
            data['utilization'] = (data['scheduled_hours'] / total_available) * 100 if total_available > 0 else 0
        
        return cell_utilization
    
    @staticmethod
    def get_bottleneck_analysis(scheduling_result: SchedulingResult) -> List[Dict]:
        """Identifica cuellos de botella"""
        utilization = SchedulingAnalyzer.get_utilization_analysis(scheduling_result)
        
        bottlenecks = []
        for cell_name, data in utilization.items():
            if data['utilization'] > 80:  # Umbral de cuello de botella
                bottlenecks.append({
                    'cell': cell_name,
                    'utilization': data['utilization'],
                    'type': 'high_utilization'
                })
        
        return sorted(bottlenecks, key=lambda x: x['utilization'], reverse=True)
