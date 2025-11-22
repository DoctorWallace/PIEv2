from __future__ import annotations

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _


class Laboratory(models.Model):
    name = models.CharField(max_length=150)
    location = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    num_cells = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:  # pragma: no cover - simple display
        return self.name

    def clean(self) -> None:
        super().clean()
        if self.pk:
            existing_cells = self.cells.count()
            if self.num_cells < existing_cells:
                # Simpler policy: do not delete automatically; ask the user to keep or edit cells first.
                raise ValidationError(
                    {
                        "num_cells": _(
                            f"No se puede reducir por debajo de celdas existentes ({existing_cells}). "
                            "Elimina o ajusta las celdas manualmente antes de reducir num_cells."
                        )
                    }
                )

    def save(self, *args, **kwargs) -> None:
        """Persist laboratory and ensure declared hot cells exist."""
        super().save(*args, **kwargs)
        self._sync_cells_with_count()

    def _sync_cells_with_count(self) -> None:
        """
        Ensure the lab has exactly `num_cells` HotCell objects when num_cells grows.
        If num_cells decreases we keep existing cells (validated in `clean`).
        """
        existing = self.cells.count()
        if self.num_cells > existing:
            for i in range(existing + 1, self.num_cells + 1):
                HotCell.objects.create(
                    laboratory=self, name=f"Celda {i}", shielding_level=HotCell.ShieldingLevel.MEDIUM
                )


class HotCell(models.Model):
    class ShieldingLevel(models.TextChoices):
        LOW = "LOW", _("Baja activación")
        MEDIUM = "MEDIUM", _("Media activación")
        HIGH = "HIGH", _("Alta activación")

    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="cells")
    name = models.CharField(max_length=100)
    shielding_level = models.CharField(
        max_length=10, choices=ShieldingLevel.choices, default=ShieldingLevel.MEDIUM
    )
    capacity_samples = models.PositiveIntegerField(default=1)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ("laboratory", "name")
        ordering = ["laboratory__name", "name"]

    def __str__(self) -> str:  # pragma: no cover - simple display
        return f"{self.name} ({self.laboratory.name})"


class SampleType(models.Model):
    code = models.CharField(max_length=10, unique=True)
    description = models.CharField(max_length=200)

    class Meta:
        ordering = ["code"]

    def __str__(self) -> str:  # pragma: no cover - simple display
        return f"{self.code} - {self.description}"


class Technique(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    sample_type = models.ForeignKey(SampleType, on_delete=models.SET_NULL, null=True, blank=True)
    setup_time = models.DurationField(default=timedelta)
    test_time = models.DurationField(default=timedelta)
    post_time = models.DurationField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover - simple display
        return self.name


class Equipment(models.Model):
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    equipment_type = models.CharField(max_length=100, blank=True)
    hot_cell = models.ForeignKey(HotCell, on_delete=models.CASCADE, related_name="equipment")
    techniques = models.ManyToManyField(Technique, related_name="equipment", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover - simple display
        return self.name


class TransferPath(models.Model):
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="transfer_paths")
    origin_cell = models.ForeignKey(
        HotCell, on_delete=models.CASCADE, related_name="outgoing_transfers"
    )
    destination_cell = models.ForeignKey(
        HotCell, on_delete=models.CASCADE, related_name="incoming_transfers"
    )
    transfer_time = models.DurationField(default=timedelta)

    class Meta:
        unique_together = ("laboratory", "origin_cell", "destination_cell")
        ordering = ["laboratory__name", "origin_cell__name", "destination_cell__name"]

    def clean(self) -> None:
        super().clean()
        if not self.origin_cell or not self.destination_cell or not self.laboratory:
            return
        if self.origin_cell.laboratory != self.laboratory or self.destination_cell.laboratory != self.laboratory:
            raise ValidationError("Las celdas deben pertenecer al laboratorio indicado.")
        if self.origin_cell == self.destination_cell:
            raise ValidationError("Origen y destino no pueden ser la misma celda.")

    def __str__(self) -> str:  # pragma: no cover - simple display
        return f"{self.origin_cell} -> {self.destination_cell} ({self.transfer_time})"


class Scenario(models.Model):
    name = models.CharField(max_length=150)
    laboratory = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="scenarios")
    sample_type = models.ForeignKey(SampleType, on_delete=models.CASCADE)
    num_samples = models.PositiveIntegerField(default=1)
    arrival_delay = models.DurationField(default=timedelta)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover - simple display
        return self.name


class ScenarioStep(models.Model):
    scenario = models.ForeignKey(Scenario, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveIntegerField()
    technique = models.ForeignKey(Technique, on_delete=models.CASCADE)
    hot_cell = models.ForeignKey(HotCell, on_delete=models.CASCADE, related_name="steps")

    class Meta:
        ordering = ["order"]
        unique_together = ("scenario", "order")

    def __str__(self) -> str:  # pragma: no cover - simple display
        return f"{self.scenario.name} - Paso {self.order}"
