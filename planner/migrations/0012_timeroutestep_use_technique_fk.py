from django.db import migrations, models
import django.db.models.deletion
from django.core.validators import MinValueValidator, MaxValueValidator


def _migrate_timeroute_steps(apps, schema_editor):
    TimeRouteStep = apps.get_model('planner', 'TimeRouteStep')
    Technique = apps.get_model('planner', 'Technique')
    
    for step in TimeRouteStep.objects.all():
        legacy_code = getattr(step, 'legacy_technique_code', None)
        if not legacy_code:
            continue
        
        tech = Technique.objects.filter(tech_id=legacy_code).first()
        if not tech:
            raise ValueError(
                f"No existe Technique con tech_id='{legacy_code}' para TimeRouteStep id={step.id}"
            )
        
        step.technique = tech
        if getattr(step, 'default_batch_size', None) in (None, 0):
            step.default_batch_size = 1
        if getattr(step, 'default_unattended_fraction', None) is None:
            step.default_unattended_fraction = 0.0
        step.save()


class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0011_hotcellconfig_route_techniqueold_and_more'),
    ]

    operations = [
        migrations.RenameField(
            model_name='timeroutestep',
            old_name='technique_id',
            new_name='legacy_technique_code',
        ),
        migrations.AddField(
            model_name='timeroutestep',
            name='default_batch_size',
            field=models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)], verbose_name='Tamaño de lote por defecto'),
        ),
        migrations.AddField(
            model_name='timeroutestep',
            name='default_unattended_fraction',
            field=models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(1.0)], verbose_name='Fracción desatendida por defecto'),
        ),
        migrations.AddField(
            model_name='timeroutestep',
            name='technique',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, to='planner.technique', verbose_name='Técnica'),
        ),
        migrations.RunPython(_migrate_timeroute_steps, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='timeroutestep',
            name='technique',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='planner.technique', verbose_name='Técnica'),
        ),
        migrations.RemoveField(
            model_name='timeroutestep',
            name='legacy_technique_code',
        ),
    ]
