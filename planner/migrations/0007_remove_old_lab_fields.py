# planner/migrations/0007_remove_old_lab_fields.py
from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0006_remove_old_technique_fields'),
    ]

    operations = [
        # Eliminar campos antiguos del modelo Lab
        migrations.RemoveField(
            model_name='lab',
            name='lab',
        ),
        migrations.RemoveField(
            model_name='lab',
            name='typology',
        ),
        migrations.RemoveField(
            model_name='lab',
            name='hours_per_day',
        ),
    ]

