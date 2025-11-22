from django.contrib import admin
from .models import (
    Lab,
    Technique,
    LabUnit,
    Scenario,
    Allocation,
    Property,
    Coverage,
    Synergy,
    Logistics,
    Weight,
    StationLayout,
    StationConnection,
    WorkCell,
    AllocationRoute,
    AllocationStep,
)

admin.site.register(Lab)
admin.site.register(Technique)
admin.site.register(LabUnit)
admin.site.register(Scenario)
admin.site.register(Allocation)
admin.site.register(Property)
admin.site.register(Coverage)
admin.site.register(Synergy)
admin.site.register(Logistics)
admin.site.register(Weight)
admin.site.register(StationLayout)
admin.site.register(StationConnection)
admin.site.register(WorkCell)
admin.site.register(AllocationRoute)
admin.site.register(AllocationStep)
