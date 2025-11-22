# planner/migrations/0003_add_lab_fields_safe.py
from django.db import migrations, models
import uuid
from django.core.validators import MinValueValidator, MaxValueValidator

# Mapeo desde el viejo 'typology' al nuevo 'type'
def map_typology_to_type(typ):
    if not typ:
        return "Conventional"
    t = str(typ).strip().lower()
    if "hot" in t:
        return "HotCell"
    if "extern" in t or "partner" in t:
        return "External"
    return "Conventional"

def map_typology_to_is_hotcell(typ):
    if not typ:
        return False
    return "hot" in str(typ).strip().lower()

def backfill_new_fields_from_legacy(apps, schema_editor):
    Lab = apps.get_model('planner', 'Lab')
    # OJO: este modelo histórico NO conoce atributos nuevos como propiedades Python,
    # pero sí podemos leer/escribir columnas existentes.
    for lab in Lab.objects.all():
        # name desde la columna antigua 'lab'
        old_name = getattr(lab, 'lab', None)
        if not getattr(lab, 'name', None):
            lab.name = old_name or f"Lab {lab.pk}"

        # type & is_hotcell desde 'typology'
        old_typ = getattr(lab, 'typology', None)
        if not getattr(lab, 'type', None):
            lab.type = map_typology_to_type(old_typ)
        if getattr(lab, 'is_hotcell', None) is None:
            lab.is_hotcell = map_typology_to_is_hotcell(old_typ)

        # working_hours_per_day desde 'hours_per_day'
        old_hpd = getattr(lab, 'hours_per_day', None)
        if getattr(lab, 'working_hours_per_day', None) is None:
            lab.working_hours_per_day = old_hpd if old_hpd is not None else 8.0

        # uid nuevo
        if not getattr(lab, 'uid', None):
            lab.uid = uuid.uuid4()

        lab.save()

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0002_hotcell_processplan_cell_processstep_samplebatch_and_more'),
    ]

    operations = [
        # === AÑADIR SOLO LOS CINCO CAMPOS QUE FALTAN EN TU TABLA ===
        migrations.AddField(
            model_name='lab',
            name='uid',
            field=models.UUIDField(
                null=True, editable=False, unique=False,
                verbose_name='Lab UID',
                help_text='Auto-generated unique identifier for external references.'
            ),
        ),
        migrations.AddField(
            model_name='lab',
            name='name',
            field=models.CharField(
                max_length=120, null=True,
                verbose_name='Lab name',
                help_text="Editable display name for the laboratory (e.g., 'Hot Cell CIEMAT')."
            ),
        ),
        migrations.AddField(
            model_name='lab',
            name='type',
            field=models.CharField(
                max_length=20, null=True,
                choices=[('HotCell', 'Hot Cell'),
                         ('Conventional', 'Conventional Lab'),
                         ('External', 'External Partner')],
                verbose_name='Lab type',
                help_text='Category used for planning and logistics.'
            ),
        ),
        migrations.AddField(
            model_name='lab',
            name='working_hours_per_day',
            field=models.FloatField(
                null=True,
                validators=[MinValueValidator(0), MaxValueValidator(24)],
                verbose_name='Working hours per day',
                help_text='Nominal daily availability (hours) before applying OEE.'
            ),
        ),
        migrations.AddField(
            model_name='lab',
            name='is_hotcell',
            field=models.BooleanField(
                null=True,
                verbose_name='Is Hot Cell',
                help_text='Mark this lab as a Hot Cell facility.'
            ),
        ),

        # === RELLENO DESDE CAMPOS ANTIGUOS (lab, typology, hours_per_day) ===
        migrations.RunPython(backfill_new_fields_from_legacy, migrations.RunPython.noop),

        # === ENDURECER: NOT NULL + DEFAULTS + UNIQUE ===
        migrations.AlterField(
            model_name='lab',
            name='uid',
            field=models.UUIDField(
                default=uuid.uuid4, editable=False, unique=True,
                verbose_name='Lab UID',
                help_text='Auto-generated unique identifier for external references.'
            ),
        ),
        migrations.AlterField(
            model_name='lab',
            name='name',
            field=models.CharField(
                max_length=120,
                verbose_name='Lab name',
                help_text="Editable display name for the laboratory (e.g., 'Hot Cell CIEMAT')."
            ),
        ),
        migrations.AlterField(
            model_name='lab',
            name='type',
            field=models.CharField(
                max_length=20,
                choices=[('HotCell', 'Hot Cell'),
                         ('Conventional', 'Conventional Lab'),
                         ('External', 'External Partner')],
                default='Conventional',
                verbose_name='Lab type',
                help_text='Category used for planning and logistics.'
            ),
        ),
        migrations.AlterField(
            model_name='lab',
            name='working_hours_per_day',
            field=models.FloatField(
                default=8.0,
                validators=[MinValueValidator(0), MaxValueValidator(24)],
                verbose_name='Working hours per day',
                help_text='Nominal daily availability (hours) before applying OEE.'
            ),
        ),
        migrations.AlterField(
            model_name='lab',
            name='is_hotcell',
            field=models.BooleanField(
                default=False,
                verbose_name='Is Hot Cell',
                help_text='Mark this lab as a Hot Cell facility.'
            ),
        ),
    ]
