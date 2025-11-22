from django.db import models

class Technique(models.Model):
    tech_id = models.CharField(max_length=50, unique=True)
    technique = models.CharField(max_length=120)
    category = models.CharField(max_length=50)
    stage = models.CharField(max_length=60)
    duration_hr = models.FloatField()
    setup_hr = models.FloatField()
    hotcell = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["stage", "technique"]

    def __str__(self):
        return f"{self.technique} [{self.tech_id}]"

class Route(models.Model):
    name = models.CharField(max_length=120, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class RouteStep(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="steps")
    technique = models.ForeignKey(Technique, on_delete=models.PROTECT)
    order = models.PositiveIntegerField(default=0)
    batch_size = models.PositiveIntegerField(default=1)
    unattended_frac = models.FloatField(default=0.0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.route.name} - {self.technique.tech_id} (orden {self.order})"

class HotCellConfig(models.Model):
    name = models.CharField(max_length=80, unique=True)
    annual_available_hr = models.FloatField(default=1200.0)  # p.ej. 6 h/día * 200 días

    def __str__(self):
        return f"{self.name} ({self.annual_available_hr}h/año)"

class Scenario(models.Model):
    """Un escenario = (ruta + nº muestras + celda). Se usa para comparar varios."""
    name = models.CharField(max_length=120, unique=True)
    route = models.ForeignKey(Route, on_delete=models.PROTECT)
    n_samples = models.PositiveIntegerField(default=1)
    hotcell_config = models.ForeignKey(HotCellConfig, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.route.name} ({self.n_samples} muestras)"

    class Meta:
        ordering = ["-created_at"]
