# planner/migrations/0005_fix_technique_fields_safe.py
from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator

def backfill_technique_fields(apps, schema_editor):
    """Rellena los nuevos campos de Technique desde los campos existentes"""
    Technique = apps.get_model('planner', 'Technique')
    for t in Technique.objects.all():
        # Si no hay 'planned_duration_hr', usar 'duration_hr'
        if getattr(t, 'planned_duration_hr', None) is None:
            old_duration = getattr(t, 'duration_hr', None)
            t.planned_duration_hr = old_duration if old_duration is not None else 1.0
        
        # Si no hay 'setup_time_hr', usar 'setup_hr'
        if getattr(t, 'setup_time_hr', None) is None:
            old_setup = getattr(t, 'setup_hr', None)
            t.setup_time_hr = old_setup if old_setup is not None else 0.0
        
        # Si no hay 'requires_hotcell', usar 'hotcell'
        if getattr(t, 'requires_hotcell', None) is None:
            old_hotcell = getattr(t, 'hotcell', None)
            t.requires_hotcell = old_hotcell if old_hotcell is not None else False
        
        t.save()

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0004_add_technique_name_safe'),
    ]

    operations = [
        # Añadir nuevos campos como nullable
        migrations.AddField(
            model_name='technique',
            name='planned_duration_hr',
            field=models.FloatField(
                null=True,
                validators=[MinValueValidator(0)],
                verbose_name='Planned duration [h/sample]',
                help_text='Nominal processing time per sample, in hours.'
            ),
        ),
        migrations.AddField(
            model_name='technique',
            name='setup_time_hr',
            field=models.FloatField(
                null=True,
                validators=[MinValueValidator(0)],
                verbose_name='Setup/changeover [h]',
                help_text='Typical setup time before the first sample or after a sequence change.'
            ),
        ),
        migrations.AddField(
            model_name='technique',
            name='requires_hotcell',
            field=models.BooleanField(
                null=True,
                verbose_name='Requires Hot Cell',
                help_text='If true, this technique must be performed in a Hot Cell.'
            ),
        ),
        
        # Rellenar desde campos existentes
        migrations.RunPython(backfill_technique_fields, migrations.RunPython.noop),
        
        # Endurecer campos (NOT NULL + defaults)
        migrations.AlterField(
            model_name='technique',
            name='planned_duration_hr',
            field=models.FloatField(
                validators=[MinValueValidator(0)],
                verbose_name='Planned duration [h/sample]',
                help_text='Nominal processing time per sample, in hours.'
            ),
        ),
        migrations.AlterField(
            model_name='technique',
            name='setup_time_hr',
            field=models.FloatField(
                default=0.0,
                validators=[MinValueValidator(0)],
                verbose_name='Setup/changeover [h]',
                help_text='Typical setup time before the first sample or after a sequence change.'
            ),
        ),
        migrations.AlterField(
            model_name='technique',
            name='requires_hotcell',
            field=models.BooleanField(
                default=False,
                verbose_name='Requires Hot Cell',
                help_text='If true, this technique must be performed in a Hot Cell.'
            ),
        ),
    ]

