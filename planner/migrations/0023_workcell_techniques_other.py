from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0022_alter_lab_type"),
    ]

    operations = [
        migrations.AddField(
            model_name="workcell",
            name="other_techniques",
            field=models.CharField(
                blank=True,
                help_text="Descripción libre si la celda se usa para algo no listado.",
                max_length=200,
                verbose_name="Otras técnicas/uso",
            ),
        ),
        migrations.AddField(
            model_name="workcell",
            name="techniques",
            field=models.ManyToManyField(
                blank=True,
                related_name="work_cells",
                to="planner.technique",
                verbose_name="Técnicas asociadas",
            ),
        ),
    ]
