from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0015_alter_scenario_options_scenario_created_at_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="StationLayout",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "station_name",
                    models.CharField(max_length=120, verbose_name="Nombre de estación"),
                ),
                ("pos_x", models.FloatField(default=0.0, verbose_name="Posición X")),
                ("pos_y", models.FloatField(default=0.0, verbose_name="Posición Y")),
                (
                    "capacity",
                    models.PositiveIntegerField(
                        default=1, verbose_name="Capacidad declarada"
                    ),
                ),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "lab",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="station_layouts",
                        to="planner.lab",
                        verbose_name="Laboratorio",
                    ),
                ),
            ],
            options={
                "verbose_name": "Layout de estación",
                "verbose_name_plural": "Layouts de estación",
                "unique_together": {("lab", "station_name")},
            },
        ),
    ]
