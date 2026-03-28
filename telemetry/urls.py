from django.urls import path

from telemetry.views import (
    get_braking_efficiency,
    get_grip_utilization,
    get_lap_time,
    get_time_lost_per_section,
    get_top_speed,
)

urlpatterns = [
    path("getLapTime", get_lap_time, name="getLapTime"),
    path("topSpeed", get_top_speed, name="topSpeed"),
    path("timeLostPerSection", get_time_lost_per_section, name="timeLostPerSection"),
    path("brakingEfficiency", get_braking_efficiency, name="brakingEfficiency"),
    path("gripUtilization", get_grip_utilization, name="gripUtilization"),
]
