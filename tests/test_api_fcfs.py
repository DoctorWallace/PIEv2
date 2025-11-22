from __future__ import annotations

import json

from django.test import TestCase
from django.urls import reverse

from planner.models import Lab, LabUnit, StationLayout, Technique


class ScheduleApiTests(TestCase):
    def setUp(self):
        self.lab = Lab.objects.create(
            name="Lab FCFS",
            country="ES",
            type="HotCell",
            working_hours_per_day=8,
            oee=0.9,
        )
        self.tech = Technique.objects.create(
            tech_id="REC",
            technique="Recepción",
            category="Initial",
            stage="1. Manejo inicial",
            duration_hr=1.0,
            setup_hr=0.0,
        )
        LabUnit.objects.create(lab=self.lab, technique=self.tech, machines=1)
        StationLayout.objects.create(
            lab=self.lab,
            station_name=self.tech.technique,
            pos_x=0,
            pos_y=0,
            capacity=1,
        )

    def test_schedule_fcfs_api_returns_makespan(self):
        url = reverse("planner:api_schedule_fcfs")
        payload = {
            "lab_id": self.lab.pk,
            "scenario": {
                "name": "Demo",
                "lots": {"TipoA": 2},
                "routes": {"TipoA": [self.tech.technique]},
            },
            "durations": {self.tech.technique: {"default": 1.0}},
            "t_transfer": 0.0,
        }
        response = self.client.post(
            url, data=json.dumps(payload), content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        events = data["events"]
        self.assertEqual(len(events), 2)
        makespan = data["makespan_h"]
        max_end = max(event["end_h"] for event in events)
        self.assertAlmostEqual(makespan, max_end)
        self.assertAlmostEqual(makespan, 2.0)
