from django.db import migrations, models

def backfill_technique_name(apps, schema_editor):
    Technique = apps.get_model('planner', 'Technique')
    for t in Technique.objects.all():
        # Si no hay 'name', intenta usar la columna antigua 'technique'
        if not getattr(t, 'name', None):
            legacy = getattr(t, 'technique', None)
            t.name = legacy or f"Technique {t.pk}"
            t.save(update_fields=['name'])

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0003_add_lab_fields_safe'),  # ajusta si tu última migración tiene otro nombre
    ]

    operations = [
        migrations.AddField(
            model_name='technique',
            name='name',
            field=models.CharField(
                max_length=120,
                null=True,  # temporal para no romper filas existentes
                verbose_name='Technique name',
                help_text='Human-readable name (e.g., Reception, Dimensional Metrology, Tensile).'
            ),
        ),
        migrations.RunPython(backfill_technique_name, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='technique',
            name='name',
            field=models.CharField(
                max_length=120,
                null=False,
                verbose_name='Technique name',
                help_text='Human-readable name (e.g., Reception, Dimensional Metrology, Tensile).'
            ),
        ),
    ]
