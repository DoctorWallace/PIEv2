# planner/migrations/0006_remove_old_technique_fields.py
from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0005_fix_technique_fields_safe'),
    ]

    operations = [
        # Eliminar campos antiguos que ya no se usan
        migrations.RemoveField(
            model_name='technique',
            name='technique',
        ),
        migrations.RemoveField(
            model_name='technique',
            name='duration_hr',
        ),
        migrations.RemoveField(
            model_name='technique',
            name='setup_hr',
        ),
        migrations.RemoveField(
            model_name='technique',
            name='hotcell',
        ),
    ]

