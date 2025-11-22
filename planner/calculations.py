"""
Módulo de cálculos para el planificador PIE multiobjetivo
"""
import numpy as np
import pandas as pd
import math
from typing import Dict, List, Tuple, Any
from .models import *


class PIEPlannerCalculator:
    """Calculadora principal para el planificador PIE"""
    
    def __init__(self):
        self.synergy_matrix = {}
        self.effective_durations = None
    
    def build_synergy_matrix(self) -> Dict[Tuple[str, str], float]:
        """Construye la matriz de sinergias entre técnicas"""
        S = {}
        synergies = Synergy.objects.all()
        
        for synergy in synergies:
            t1, t2 = synergy.tech1.tech_id, synergy.tech2.tech_id
            sv = synergy.s_value
            S[(t1, t2)] = sv
            S[(t2, t1)] = sv  # Simétrica
        
        self.synergy_matrix = S
        return S
    
    def productive_hours_per_day(self, lab: Lab) -> float:
        """Calcula las horas productivas por día de un laboratorio"""
        return lab.working_hours_per_day * lab.oee
    
    def build_effective_durations(self, synergy_cap: float = 0.45) -> pd.DataFrame:
        """Construye las duraciones efectivas considerando sinergias"""
        if not self.synergy_matrix:
            self.build_synergy_matrix()
        
        # Obtener datos de técnicas
        techniques_data = []
        for tech in Technique.objects.all():
            planned_duration = getattr(tech, 'planned_duration_hr', getattr(tech, 'duration_hr', 0.0))
            setup_time = getattr(tech, 'setup_time_hr', getattr(tech, 'setup_hr', 0.0))
            hotcell_required = getattr(tech, 'requires_hotcell', getattr(tech, 'hotcell', False))
            tech_name = getattr(tech, 'name', getattr(tech, 'technique', ''))

            techniques_data.append({
                'tech_id': tech.tech_id,
                'duration_hr': planned_duration,
                'setup_hr': setup_time,
                'stage': tech.stage,
                'hotcell': hotcell_required,
                'category': tech.category,
                'technique': tech_name
            })
        
        T = pd.DataFrame(techniques_data).set_index('tech_id')
        
        # Obtener asignaciones por laboratorio
        alloc_counts = {}
        for alloc in Allocation.objects.all():
            key = (alloc.lab.name, alloc.technique.tech_id)
            if key not in alloc_counts:
                alloc_counts[key] = 0
            alloc_counts[key] += alloc.samples
        
        # Obtener técnicas presentes por laboratorio
        present_by_lab = {}
        for (lab_name, tech_id), samples in alloc_counts.items():
            if samples > 0:
                if lab_name not in present_by_lab:
                    present_by_lab[lab_name] = set()
                present_by_lab[lab_name].add(tech_id)
        
        # Calcular duraciones efectivas
        rows = []
        for (lab_name, tech_id), samples in alloc_counts.items():
            if samples == 0:
                continue
                
            lab = Lab.objects.get(name=lab_name)
            base = T.loc[tech_id, 'duration_hr']
            setup = T.loc[tech_id, 'setup_hr']
            
            # Calcular sinergias por co-localización
            s_sum = 0.0
            for other_tech in present_by_lab.get(lab_name, []):
                if other_tech == tech_id:
                    continue
                s_sum += self.synergy_matrix.get((tech_id, other_tech), 0.0)
            
            s_sum = min(s_sum, synergy_cap)
            eff = base * (1.0 - s_sum)
            
            # Obtener número de máquinas
            try:
                lab_unit = LabUnit.objects.get(lab=lab, technique__tech_id=tech_id)
                machines = lab_unit.machines
            except LabUnit.DoesNotExist:
                machines = 0
            
            phpd = self.productive_hours_per_day(lab)
            
            rows.append({
                'lab': lab_name,
                'tech_id': tech_id,
                'stage': T.loc[tech_id, 'stage'],
                'technique': T.loc[tech_id, 'technique'],
                'category': T.loc[tech_id, 'category'],
                'hotcell': T.loc[tech_id, 'hotcell'],
                'duration_hr_eff': eff,
                'setup_hr': setup,
                'machines': machines,
                'phpd': phpd,
                'samples': samples
            })
        
        self.effective_durations = pd.DataFrame(rows)
        return self.effective_durations
    
    def stage_order_key(self, stage_name: str) -> Tuple[int, str]:
        """Función para ordenar etapas"""
        try:
            num = int(str(stage_name).split(".")[0])
        except Exception:
            num = 999
        return (num, str(stage_name))
    
    def schedule_simple(self, scenario: Scenario, synergy_cap: float = 0.45) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Programación simple de etapas"""
        if self.effective_durations is None:
            self.build_effective_durations(synergy_cap)
        
        # Obtener asignaciones del escenario
        allocations = Allocation.objects.filter(scenario=scenario)
        alloc_data = []
        for alloc in allocations:
            alloc_data.append({
                'lab': alloc.lab.name,
                'tech_id': alloc.technique.tech_id,
                'samples': alloc.samples
            })
        
        if not alloc_data:
            # Si no hay asignaciones, crear DataFrame vacío
            A = pd.DataFrame(columns=['lab', 'tech_id', 'samples'])
        else:
            A = pd.DataFrame(alloc_data)
        E = self.effective_durations.copy()
        
        # Merge de asignaciones con duraciones efectivas
        M = A.merge(E, on=['lab', 'tech_id'], how='left')
        
        # Calcular horas de trabajo y días necesarios
        M['work_hr'] = M['samples'] * M['duration_hr_eff'] + M['setup_hr']
        M['days_needed'] = np.where(
            M['machines'] > 0, 
            M['work_hr'] / (M['machines'] * M['phpd']), 
            np.inf
        )
        
        # Agrupar por etapa y laboratorio
        stage_groups = []
        for (stage, lab), g in M.groupby(['stage', 'lab']):
            d = g['days_needed'].replace(np.inf, np.nan).max()
            if np.isnan(d):
                d = np.inf
            stage_groups.append({
                'stage': stage, 
                'lab': lab, 
                'days_lab_stage': d
            })
        
        ST = pd.DataFrame(stage_groups)
        
        # Calcular retrasos de envío
        def shipping_delay_for_stage(participating_labs: List[str]) -> float:
            if len(participating_labs) <= 1:
                return 0.0
            
            logistics = Logistics.objects.filter(scenario=scenario)
            delay = 0.0
            
            for a in participating_labs:
                for b in participating_labs:
                    if a == b:
                        continue
                    try:
                        log = logistics.get(origen__name=a, destino__name=b)
                        d = (log.ship_days + log.docs_days + log.customs)
                        delay = max(delay, d)
                    except Logistics.DoesNotExist:
                        continue
            
            delay += scenario.ship_days_between_stages
            return delay
        
        # Construir timeline
        rows = []
        for stage, g in ST.groupby('stage'):
            labs_in = list(g['lab'].unique())
            dur = float(g['days_lab_stage'].max())
            ship = shipping_delay_for_stage(labs_in)
            rows.append({
                'stage': stage,
                'labs_involved': ','.join(labs_in),
                'stage_days': dur,
                'shipping_days': ship,
                'stage_plus_ship_days': (dur + ship) if math.isfinite(dur) else np.inf
            })
        
        timeline = pd.DataFrame(rows)
        timeline['order'] = timeline['stage'].apply(lambda s: self.stage_order_key(s)[0])
        timeline = timeline.sort_values(['order', 'stage']).reset_index(drop=True)
        
        # Calcular tiempos de inicio y fin
        start = 0.0
        starts, ends = [], []
        for _, r in timeline.iterrows():
            s = start
            e = s + r['stage_plus_ship_days']
            starts.append(s)
            ends.append(e)
            start = e
        
        timeline['t_start_days'] = starts
        timeline['t_end_days'] = ends
        
        # Resumen por técnica
        tech_sum = M[[
            'lab', 'tech_id', 'technique', 'stage', 'category', 'hotcell',
            'samples', 'duration_hr_eff', 'setup_hr', 'machines', 'phpd',
            'work_hr', 'days_needed'
        ]].copy()
        
        total_days = float(timeline['t_end_days'].max())
        denom = (tech_sum['machines'] * tech_sum['phpd'] * total_days).replace(0, np.nan)
        tech_sum['utilization_pct_day'] = (100.0 * tech_sum['work_hr'] / denom).fillna(0.0)
        
        return timeline, tech_sum
    
    def coverage_score(self, scenario: Scenario) -> float:
        """Calcula el puntaje de cobertura de información"""
        # Obtener propiedades incluidas
        props = Property.objects.filter(include=True)
        prop_weights = {p.prop_id: p.weight_vp for p in props}
        
        # Obtener coberturas
        coverages = Coverage.objects.all()
        cov_data = []
        for cov in coverages:
            cov_data.append({
                'tech_id': cov.technique.tech_id,
                'prop_id': cov.property.prop_id,
                'coverage': cov.coverage
            })
        
        cov_df = pd.DataFrame(cov_data)
        
        # Obtener asignaciones del escenario
        allocations = Allocation.objects.filter(scenario=scenario)
        alloc_data = []
        for alloc in allocations:
            alloc_data.append({
                'tech_id': alloc.technique.tech_id,
                'samples': alloc.samples
            })
        
        if not alloc_data:
            # Si no hay asignaciones, crear DataFrame vacío
            alloc_df = pd.DataFrame(columns=['tech_id', 'samples'])
            alloc_sum = pd.DataFrame(columns=['tech_id', 'samples'])
        else:
            alloc_df = pd.DataFrame(alloc_data)
            alloc_sum = alloc_df.groupby('tech_id')['samples'].sum().reset_index()
        
        # Merge
        merged = cov_df.merge(alloc_sum, on='tech_id', how='left').fillna({'samples': 0})
        
        # Calcular puntaje de información
        info = 0.0
        for pid, w in prop_weights.items():
            sub = merged[merged['prop_id'] == pid]
            if sub.empty:
                continue
            
            max_s = sub['samples'].max() if (sub['samples'] > 0).any() else 1.0
            frac = 1.0
            
            for _, rr in sub.iterrows():
                c = float(rr['coverage']) * (float(rr['samples']) / max_s)
                c = max(0.0, min(c, 1.0))
                frac *= (1.0 - c)
            
            info += w * (1.0 - frac)
        
        return float(info)
    
    def hotcell_load(self, scenario: Scenario) -> float:
        """Calcula la carga de hot cell"""
        allocations = Allocation.objects.filter(scenario=scenario)
        hot_hr = 0.0
        
        for alloc in allocations:
            requires_hotcell = getattr(alloc.technique, 'requires_hotcell', getattr(alloc.technique, 'hotcell', False))
            if requires_hotcell:
                # Obtener duración efectiva
                if self.effective_durations is not None:
                    eff_row = self.effective_durations[
                        (self.effective_durations['lab'] == alloc.lab.name) &
                        (self.effective_durations['tech_id'] == alloc.technique.tech_id)
                    ]
                    if not eff_row.empty:
                        duration_eff = eff_row.iloc[0]['duration_hr_eff']
                        setup_hr = eff_row.iloc[0]['setup_hr']
                    else:
                        duration_eff = getattr(alloc.technique, 'planned_duration_hr', getattr(alloc.technique, 'duration_hr', 0.0))
                        setup_hr = getattr(alloc.technique, 'setup_time_hr', getattr(alloc.technique, 'setup_hr', 0.0))
                else:
                    duration_eff = getattr(alloc.technique, 'planned_duration_hr', getattr(alloc.technique, 'duration_hr', 0.0))
                    setup_hr = getattr(alloc.technique, 'setup_time_hr', getattr(alloc.technique, 'setup_hr', 0.0))
                
                hot_hr += alloc.samples * duration_eff + setup_hr
        
        return hot_hr
    
    def risk_score(self, scenario: Scenario) -> float:
        """Calcula el puntaje de riesgo"""
        base = scenario.base_risk
        logistics = Logistics.objects.filter(scenario=scenario)
        risk_penalty = sum(log.risk_penalty for log in logistics)
        return base + risk_penalty
    
    def compute_objectives(self, weight_set: Weight, info: float, 
                          makespan_days: float, hot_hr: float, risk: float) -> Dict[str, float]:
        """Calcula los objetivos normalizados y la utilidad"""
        n0 = weight_set.n0
        info_norm = info / (n0 + 1e-9)
        time_norm = makespan_days / 365.0
        cell_norm = hot_hr / (365.0 * 8.0)
        risk_norm = risk
        
        utility = (
            weight_set.w_info * info_norm - 
            weight_set.w_time * time_norm - 
            weight_set.w_cell * cell_norm - 
            weight_set.w_risk * risk_norm
        )
        
        return {
            'utility': utility,
            'info_norm': info_norm,
            'time_norm': time_norm,
            'cell_norm': cell_norm,
            'risk_norm': risk_norm
        }
    
    def calculate_scenario(self, scenario: Scenario, weight_set: Weight, 
                          synergy_cap: float = 0.45) -> Dict[str, float]:
        """Calcula todos los KPIs para un escenario"""
        # Construir duraciones efectivas
        self.build_effective_durations(synergy_cap)
        
        # Programar
        timeline, tech_sum = self.schedule_simple(scenario, synergy_cap)
        
        # Calcular KPIs
        makespan_days = float(timeline['t_end_days'].max())
        info = self.coverage_score(scenario)
        risk = self.risk_score(scenario)
        hot_hr = self.hotcell_load(scenario)
        
        # Calcular objetivos
        objectives = self.compute_objectives(weight_set, info, makespan_days, hot_hr, risk)
        
        return {
            'makespan_days': makespan_days,
            'info_score': info,
            'risk_score': risk,
            'hotcell_hours': hot_hr,
            **objectives
        }
    
    def get_detailed_results(self, scenario: Scenario, weight_set: Weight, 
                           synergy_cap: float = 0.45) -> Dict[str, Any]:
        """Obtiene resultados detallados incluyendo timeline y análisis"""
        # Construir duraciones efectivas
        self.build_effective_durations(synergy_cap)
        
        # Programar
        timeline, tech_sum = self.schedule_simple(scenario, synergy_cap)
        
        # Calcular KPIs
        makespan_days = float(timeline['t_end_days'].max())
        info = self.coverage_score(scenario)
        risk = self.risk_score(scenario)
        hot_hr = self.hotcell_load(scenario)
        
        # Calcular objetivos
        objectives = self.compute_objectives(weight_set, info, makespan_days, hot_hr, risk)
        
        # Análisis de cuellos de botella
        bottlenecks_time = tech_sum.replace([np.inf, -np.inf], np.nan).dropna(
            subset=['days_needed']
        ).sort_values('days_needed', ascending=False).head(10)
        
        bottlenecks_util = tech_sum.sort_values(
            'utilization_pct_day', ascending=False
        ).head(10)
        
        return {
            'timeline': timeline.to_dict('records'),
            'tech_summary': tech_sum.to_dict('records'),
            'bottlenecks_time': bottlenecks_time.to_dict('records'),
            'bottlenecks_util': bottlenecks_util.to_dict('records'),
            'kpis': {
                'makespan_days': makespan_days,
                'info_score': info,
                'risk_score': risk,
                'hotcell_hours': hot_hr,
                **objectives
            }
        }
