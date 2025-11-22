from django.db import migrations, models
import uuid

def populate_lab_uid(apps, schema_editor):
    Lab = apps.get_model('planner', 'Lab')
    for lab in Lab.objects.all():
        if not getattr(lab, 'uid', None):
            lab.uid = uuid.uuid4()
            lab.save(update_fields=['uid'])

class Migration(migrations.Migration):

    dependencies = [
        ('planner', '0001_initial'),
    ]

    operations = [
        # Paso A: añadir como nullable (sin unique todavía)
        migrations.AddField(
            model_name='lab',
            name='uid',
            field=models.UUIDField(null=True, editable=False, verbose_name='Lab UID', help_text='Auto-generated unique identifier for external references.'),
        ),
        # Paso B: rellenar con uuids
        migrations.RunPython(populate_lab_uid, migrations.RunPython.noop),
        # Paso C: endurecer (no null, unique)
        migrations.AlterField(
            model_name='lab',
            name='uid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name='Lab UID', help_text='Auto-generated unique identifier for external references.'),
        ),
    ]
