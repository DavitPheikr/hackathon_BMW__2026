from django.db.models import F, Max
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET

from analysis.brakingEfficiency import compute_braking_efficiency
from analysis.gripUtilization import compute_grip_utilization
from analysis.lapTime import compute_lap_times, compute_time_lost_per_section
from telemetry.models import TopicStateEstimation


@require_GET
def get_lap_time(request: HttpRequest) -> JsonResponse:
    segment = request.GET.get("segment")

    if "start_ns" in request.GET or "end_ns" in request.GET:
        return JsonResponse(
            {
                "error": "start_ns/end_ns are not supported.",
                "details": "Provide only 'segment'; API computes segment start/end/duration.",
            },
            status=400,
        )

    try:    
        payload = compute_lap_times(segment=segment)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception as exc:
        return JsonResponse(
            {
                "error": "Unable to compute lap times.",
                "details": str(exc),
            },
            status=500,
        )

    return JsonResponse(payload)


@require_GET
def get_top_speed(request: HttpRequest) -> JsonResponse:
    top_speeds = list(
        TopicStateEstimation.objects.exclude(v_mps__isnull=True)
        .values(race_id=F("record__race_id"))
        .annotate(top_speed_mps=Max("v_mps"))
        .order_by("race_id")
    )

    return JsonResponse({"topSpeeds": top_speeds})


@require_GET
def get_time_lost_per_section(request: HttpRequest) -> JsonResponse:
    try:
        payload = compute_time_lost_per_section()
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception as exc:
        return JsonResponse(
            {
                "error": "Unable to compute time lost per section.",
                "details": str(exc),
            },
            status=500,
        )

    return JsonResponse({"timeLostPerSection": payload})


@require_GET
def get_braking_efficiency(request: HttpRequest) -> JsonResponse:
    try:
        payload = compute_braking_efficiency()
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception as exc:
        return JsonResponse(
            {
                "error": "Unable to compute braking efficiency.",
                "details": str(exc),
            },
            status=500,
        )

    return JsonResponse({"brakingEfficiency": payload})


@require_GET
def get_grip_utilization(request: HttpRequest) -> JsonResponse:
    try:
        payload = compute_grip_utilization()
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception as exc:
        return JsonResponse(
            {
                "error": "Unable to compute grip utilization.",
                "details": str(exc),
            },
            status=500,
        )

    return JsonResponse({"gripUtilization": payload})
