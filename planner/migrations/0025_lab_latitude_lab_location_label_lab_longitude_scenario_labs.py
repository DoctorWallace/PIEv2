from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0024_allocationroute_allocationstep"),
    ]

    operations = [
        migrations.AddField(
            model_name="lab",
            name="latitude",
            field=models.FloatField(blank=True, help_text="Coordenada aproximada para mapas (opcional).", null=True, verbose_name="Latitud"),
        ),
        migrations.AddField(
            model_name="lab",
            name="location_label",
            field=models.CharField(blank=True, help_text="Texto opcional para mostrar en el mapa (si vacío usa el nombre).", max_length=120, verbose_name="Etiqueta en mapa"),
        ),
        migrations.AddField(
            model_name="lab",
            name="longitude",
            field=models.FloatField(blank=True, help_text="Coordenada aproximada para mapas (opcional).", null=True, verbose_name="Longitud"),
        ),
        migrations.AddField(
            model_name="scenario",
            name="labs",
            field=models.ManyToManyField(blank=True, related_name="scenarios_participated", to="planner.lab", verbose_name="Laboratorios involucrados"),
        ),
    ]
