from django.contrib import admin

from .models import Equipment, HotCell, Laboratory, SampleType, Scenario, ScenarioStep, Technique, TransferPath


class HotCellInline(admin.TabularInline):
    model = HotCell
    extra = 0


class ScenarioStepInline(admin.TabularInline):
    model = ScenarioStep
    extra = 0
    fields = ("order", "technique", "hot_cell")
    ordering = ("order",)


@admin.register(Laboratory)
class LaboratoryAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "num_cells")
    inlines = [HotCellInline]


@admin.register(HotCell)
class HotCellAdmin(admin.ModelAdmin):
    list_display = ("name", "laboratory", "shielding_level", "capacity_samples")
    list_filter = ("laboratory", "shielding_level")
    search_fields = ("name", "laboratory__name")


@admin.register(SampleType)
class SampleTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "description")
    search_fields = ("code", "description")


@admin.register(Technique)
class TechniqueAdmin(admin.ModelAdmin):
    list_display = ("name", "sample_type", "setup_time", "test_time", "post_time")
    list_filter = ("sample_type",)
    search_fields = ("name", "description")


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = ("name", "equipment_type", "hot_cell")
    list_filter = ("hot_cell",)
    search_fields = ("name", "equipment_type")
    filter_horizontal = ("techniques",)


@admin.register(TransferPath)
class TransferPathAdmin(admin.ModelAdmin):
    list_display = ("laboratory", "origin_cell", "destination_cell", "transfer_time")
    list_filter = ("laboratory",)
    search_fields = ("origin_cell__name", "destination_cell__name")


@admin.register(Scenario)
class ScenarioAdmin(admin.ModelAdmin):
    list_display = ("name", "laboratory", "sample_type", "num_samples", "arrival_delay")
    list_filter = ("laboratory", "sample_type")
    inlines = [ScenarioStepInline]


@admin.register(ScenarioStep)
class ScenarioStepAdmin(admin.ModelAdmin):
    list_display = ("scenario", "order", "technique", "hot_cell")
    list_filter = ("scenario",)
    ordering = ("scenario", "order")
