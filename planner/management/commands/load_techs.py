from django.core.management.base import BaseCommand

from planner.models import Technique

DATA = [
    # tech_id, technique, tech_type, stage, duration_hr, setup_hr, hotcell, default_unattended_fraction, notes
    ("recv_visual", "Recepción: inspección visual/superficie", "Otros", "1.Recepción", 1.0, 0.0, False, 0.0, "Tras pre-checks."),
    ("rad_survey", "Encuesta radiológica interna/contaminación", "Otros", "1.Recepción", 2.0, 0.0, True, 0.0, ""),
    ("ultra_clean", "Limpieza ultrasónica + secado + verificación", "Otros", "1.Recepción", 2.0, 0.0, True, 0.0, "Minutos de proceso; domina logística."),
    ("chem_pickling", "Decapado químico (lote)", "Otros", "2.Preparación", 4.0, 0.0, True, 0.0, "½ día–varios días según campaña."),
    ("electropolish", "Electropulido (por probeta)", "Otros", "2.Preparación", 0.25, 0.0, True, 0.0, ""),
    ("cut_wire", "Corte hilo diamante (un corte)", "Otros", "2.Seccionado", 6.0, 0.0, True, 0.2, "Run puede ir sin operador al avanzar el corte."),
    ("cut_wheel", "Serrado disco abrasivo", "Otros", "2.Seccionado", 4.0, 0.0, True, 0.0, ""),
    ("edm_outline", "EDM contorno blank CT", "Otros", "2.Seccionado", 1.0, 0.5, True, 0.5, "Erosión ~1h; campaña días con montajes."),
    ("vibropolish", "Pulido vibratorio", "Otros", "3.Metalografía", 10.0, 0.1, True, 0.85, "Run 10–20h mayormente desatendido."),
    ("chem_etch", "Ataque químico (lote pequeño)", "Otros", "3.Metalografía", 4.0, 0.0, True, 0.0, ""),
    ("tensile_rt", "Tracción (sub-size, RT)", "Traccion", "4.Mecánica", 0.5, 0.25, True, 0.0, ""),
    ("tensile_ht", "Tracción a temperatura", "Traccion", "4.Mecánica", 3.0, 0.5, True, 0.60, "2–3 ensayos/día por remojo/estabilización."),
    ("fracture", "Tenacidad (incl. precrack)", "Tenacidad", "4.Mecánica", 8.0, 0.0, True, 0.0, "≈1 jornada por probeta."),
    ("charpy", "Charpy instrumentado (en celda)", "Charpy", "4.Mecánica", 0.8, 0.2, True, 0.0, "2–10 ensayos/día."),
    ("fatigue", "Fatiga (LCF/HCF)", "Fatiga", "4.Mecánica", 24 * 5, 12.0, True, 0.95, "1d set-up + 0.5d retirada; run días–semanas."),
    ("creep_mini", "Creep (mini-frame)", "Otros", "4.Mecánica", 24 * 30, 12.0, True, 0.99, "1d set-up + 0.5d retirada; run meses–años."),
    ("spt", "Small Punch Test", "Otros", "4.Mecánica", 1.0, 0.5, True, 0.0, ""),
    ("nanoindent", "Nanoindentación (mapa)", "Microscopia", "5.Micro", 1.0, 0.0, False, 0.0, ""),
    ("fib_lamella", "FIB lamella (por sitio)", "Microscopia", "5.Micro", 3.0, 0.0, False, 0.0, ""),
    ("optical_pass", "Microscopía óptica (pase)", "Microscopia", "5.Micro", 1.0, 0.0, False, 0.0, ""),
    ("sem_eds", "SEM/EDS (encuesta + mapping)", "Microscopia", "5.Micro", 4.0, 0.0, False, 0.80, "Mapping overnight."),
    ("ebsd", "EBSD", "Microscopia", "5.Micro", 8.0, 0.0, False, 0.90, "Adquisición overnight."),
    ("housekeeping", "Housekeeping fin de día", "Otros", "9.Cierre", 1.5, 0.0, True, 0.0, ""),
    ("pack_archive", "Embalado + archivo (lote)", "Otros", "9.Cierre", 1.0, 0.0, False, 0.0, ""),
    ("prep_shipment", "Preparación de envío", "Otros", "9.Cierre", 16.0, 0.0, False, 0.5, "Coord. varios días; esperas por decaimiento."),
    ("closeout", "Documentación de cierre", "Otros", "9.Cierre", 6.0, 0.0, False, 0.0, ""),
]


class Command(BaseCommand):
    help = 'Carga las técnicas del catálogo PIE'

    def handle(self, *args, **kwargs):
        created_count = 0
        updated_count = 0

        for record in DATA:
            (
                tech_id,
                technique,
                tech_type,
                stage,
                duration_hr,
                setup_hr,
                hotcell,
                default_unattended_fraction,
                notes,
            ) = record

            defaults = dict(
                technique=technique,
                category=tech_type,
                stage=stage,
                tech_type=tech_type,
                duration_hr=duration_hr,
                setup_hr=setup_hr,
                hotcell=hotcell,
                default_unattended_fraction=default_unattended_fraction,
                notes=notes,
            )

            _, created = Technique.objects.update_or_create(
                tech_id=tech_id,
                defaults=defaults,
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Técnicas cargadas/actualizadas: {created_count} creadas, {updated_count} actualizadas"
            )
        )
