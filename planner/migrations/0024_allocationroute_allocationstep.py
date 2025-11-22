from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0023_workcell_techniques_other"),
    ]

    operations = [
        migrations.CreateModel(
            name="AllocationRoute",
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
                ("sample_type", models.CharField(choices=[("TENSION", "Tracción"), ("FATIGA", "Fatiga"), ("CHARPY", "Charpy"), ("TENACIDAD", "Tenacidad"), ("CrecGrieta", "Crecimiento de grieta"), ("GENERAL", "General")], default="GENERAL", max_length=30, verbose_name="Tipo de muestra")),
                ("name", models.CharField(blank=True, help_text="Opcional, por defecto se usa el tipo de muestra.", max_length=120, verbose_name="Nombre de ruta")),
                ("notes", models.TextField(blank=True, verbose_name="Notas")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("lab", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="internal_routes", to="planner.lab", verbose_name="Laboratorio")),
            ],
            options={
                "verbose_name": "Ruta interna de laboratorio",
                "verbose_name_plural": "Rutas internas de laboratorio",
                "ordering": ["lab", "sample_type"],
                "unique_together": {("lab", "sample_type")},
            },
        ),
        migrations.CreateModel(
            name="AllocationStep",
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
                ("order", models.PositiveIntegerField(default=1, verbose_name="Orden")),
                ("is_storage", models.BooleanField(default=False, verbose_name="Finaliza en almacenamiento")),
                ("notes", models.CharField(blank=True, max_length=200, verbose_name="Notas")),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="steps", to="planner.allocationroute", verbose_name="Ruta")),
                ("technique", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="planner.technique", verbose_name="Técnica")),
                ("workcell", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="planner.workcell", verbose_name="Celda")),
            ],
            options={
                "verbose_name": "Paso de ruta interna",
                "verbose_name_plural": "Pasos de ruta interna",
                "ordering": ["route", "order"],
                "unique_together": {("route", "order")},
            },
        ),
    ]
