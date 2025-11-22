from django.core.management.base import BaseCommand
from django.db import transaction

from planner.models import (
    Lab,
    HotCell,
    Cell,
    Resource,
    Technique,
    Transport,
)


class Command(BaseCommand):
    help = "Carga datos base de laboratorios, celdas y recursos"

    @transaction.atomic
    def handle(self, *args, **options):
        ciemat_lab, _ = Lab.objects.update_or_create(
            name="CIEMAT Hot Cell",
            defaults=dict(
                country="ES",
                working_hours_per_day=16.0,
                oee=0.85,
                bureaucracy_days=1.0,
                distance_km=450.0,
                is_hotcell=True,
                base_risk=0.15,
            ),
        )

        hotcell, _ = HotCell.objects.update_or_create(
            name="HC-CIEMAT",
            defaults=dict(
                description="Hot Cell CIEMAT principal",
                location="Madrid",
            ),
        )

        cells = {}
        cell_specs = [
            ("Recepción", "Reception", 1, 0.9),
            ("Mecánica", "Mechanical", 1, 0.9),
            ("Metalografía", "Metallography", 2, 0.9),
            ("Microscopía", "Microscopy", 1, 0.9),
            ("Almacén", "Storage", 10, 0.99),
        ]

        for order, (name, cell_type, slots, oee) in enumerate(cell_specs, start=1):
            cell, _ = Cell.objects.update_or_create(
                hotcell=hotcell,
                name=name,
                defaults=dict(
                    cell_type=cell_type,
                    concurrent_slots=slots,
                    oee=oee,
                    hours_per_day=16.0,
                    base_risk=0.1,
                    is_active=True,
                ),
            )
            cells[name] = cell

        def get_tech(code: str) -> Technique:
            return Technique.objects.get(tech_id=code)

        resource_specs = [
            ("Mecánica", "tensile_rt", 2),
            ("Mecánica", "fracture", 1),
            ("Mecánica", "fatigue", 4),
            ("Metalografía", "vibropolish", 1),
            ("Microscopía", "sem_eds", 1),
            ("Microscopía", "ebsd", 1),
        ]

        for cell_name, tech_id, machines in resource_specs:
            Resource.objects.update_or_create(
                cell=cells[cell_name],
                technique=get_tech(tech_id),
                defaults=dict(
                    machines=machines,
                    is_active=True,
                ),
            )

        transport_specs = [
            ("Recepción", "Mecánica", 0.2, 0.1, 0.0, 0.0),
            ("Mecánica", "Metalografía", 0.3, 0.2, 0.0, 0.0),
            ("Metalografía", "Microscopía", 0.5, 0.2, 0.1, 0.0),
            ("Microscopía", "Almacén", 0.4, 0.1, 0.2, 0.0),
        ]

        for origin, dest, travel, equipment, docs, customs in transport_specs:
            Transport.objects.update_or_create(
                from_cell=cells[origin],
                to_cell=cells[dest],
                defaults=dict(
                    transport_type="Internal",
                    travel_hours=travel,
                    equipment_hours=equipment,
                    docs_hours=docs,
                    customs_hours=customs,
                    time_hours=travel + equipment + docs + customs,
                ),
            )

        self.stdout.write(self.style.SUCCESS("Laboratorio, celdas y recursos base cargados."))
