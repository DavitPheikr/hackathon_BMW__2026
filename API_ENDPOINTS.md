# Frontend API Handoff

This document describes every backend API endpoint currently exposed under the Django `telemetry` app.

Base path for all endpoints:

```text
/api/
```

All endpoints are:
- `GET`
- JSON responses
- read-only
- currently unauthenticated in this project

## Quick Endpoint List

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/getLapTime` | Lap/section timing comparison between `slow` and `fast` |
| `GET` | `/api/topSpeed` | Top speed reached in each race present in the DB |
| `GET` | `/api/timeLostPerSection` | Time lost per hard-coded lap section (`slow - fast`) |
| `GET` | `/api/brakingEfficiency` | Overall braking-efficiency summary plus per-section breakdown |
| `GET` | `/api/gripUtilization` | Overall grip/tyre-utilization summary plus per-section breakdown |

---

## Shared Concepts

### Current race assumptions
Several analytics endpoints are currently demo-oriented and compare:
- `slow` = conservative / slower lap
- `fast` = best reference lap

Those endpoints are currently fixed to those 2 race IDs and use hard-coded lap section windows.

Affected endpoints:
- `/api/getLapTime`
- `/api/timeLostPerSection`
- `/api/brakingEfficiency`
- `/api/gripUtilization`

### Hard-coded sections
The current lap is split into 3 named sections:
- `snake`
- `long`
- `corner`

### Units
- timestamps are in nanoseconds unless otherwise stated
- speeds are in meters per second (`mps`)
- acceleration is in meters per second squared (`mps2`)
- distances are in meters (`m`)
- pressures are in Pascals (`Pa`)

### Common error format
Most endpoints use one of these error shapes.

`400 Bad Request`

```json
{
  "error": "..."
}
```

or, for some cases:

```json
{
  "error": "...",
  "details": "..."
}
```

`500 Internal Server Error`

```json
{
  "error": "Unable to compute ...",
  "details": "..."
}
```

---

## 1. `GET /api/getLapTime`

### What it is for
Returns timing comparison between the `slow` and `fast` demo laps.

It supports:
- full lap timing when no query param is provided
- section timing when `segment` is provided

### Query params

| Param | Required | Type | Allowed values | Notes |
|---|---|---|---|---|
| `segment` | No | string | `snake`, `long`, `corner` | If omitted or empty, backend uses `full` |

### Unsupported query params
If the request includes `start_ns` or `end_ns`, the endpoint returns `400`.

Example invalid request:

```text
/api/getLapTime?start_ns=123
```

### What it returns
The response contains:
- selected segment name
- timing block for `slow_race`
- timing block for `fast_race`
- difference block as `slow - fast`

### Response shape

```json
{
  "header": {
    "segment": "full"
  },
  "slow_race": {
    "race_id": "slow",
    "record_count": 188948,
    "db_timestamp_unit": "ns",
    "db_start": {
      "value": 1763219626170019753,
      "seconds": 1763219626.1700199
    },
    "db_end": {
      "value": 1763219707431832335,
      "seconds": 1763219707.4318323
    },
    "segment": {
      "name": "full",
      "start": {
        "value": 1763219627202000000,
        "seconds": 1763219627.202
      },
      "end": {
        "value": 1763219699245616802,
        "seconds": 1763219699.245617
      }
    },
    "duration": {
      "value": 72043616802,
      "unit": "ns",
      "milliseconds": 72043.616802,
      "seconds": 72.043616802
    }
  },
  "fast_race": {
    "race_id": "fast",
    "record_count": 172558,
    "db_timestamp_unit": "ns",
    "db_start": {
      "value": 1763219835170015771,
      "seconds": 1763219835.1700158
    },
    "db_end": {
      "value": 1763219909430016647,
      "seconds": 1763219909.4300168
    },
    "segment": {
      "name": "full",
      "start": {
        "value": 1763219835170378101,
        "seconds": 1763219835.1703782
      },
      "end": {
        "value": 1763219900130000000,
        "seconds": 1763219900.13
      }
    },
    "duration": {
      "value": 64959621899,
      "unit": "ns",
      "milliseconds": 64959.621899,
      "seconds": 64.959621899
    }
  },
  "difference": {
    "slow_minus_fast": {
      "value": 7083994903,
      "unit": "ns",
      "seconds": 7.083994903
    }
  }
}
```

### Field notes
- `db_start` / `db_end`: raw DB min/max timestamps for that race
- `segment.start` / `segment.end`: the active lap window or section window used for the comparison
- `difference.slow_minus_fast.value`: positive means `slow` took longer

### Frontend usage notes
- For the overview lap comparison card, call without params.
- For section cards, call with `segment=snake`, `segment=long`, or `segment=corner`.
- The `full` timing is currently based on the hard-coded lap window, not the literal entire DB session window.

---

## 2. `GET /api/topSpeed`

### What it is for
Returns the maximum vehicle speed reached in each race stored in the database.

This endpoint is not limited to `slow` and `fast`; it groups over all races present in the DB.

### Query params
None.

### How it works
It reads the fused vehicle speed field from state estimation:
- `TopicStateEstimation.v_mps`

For each `race_id`, it returns `MAX(v_mps)`.

### Response shape

```json
{
  "topSpeeds": [
    {
      "race_id": "fast",
      "top_speed_mps": 68.24381873500963
    },
    {
      "race_id": "slow",
      "top_speed_mps": 68.37652097798751
    }
  ]
}
```

### Field notes
- `race_id`: DB race identifier
- `top_speed_mps`: max fused vehicle speed in meters per second

### Frontend usage notes
- Good for a simple “top speed by race” table or comparison widget.
- If you want km/h on the frontend, convert with `mps * 3.6`.

---

## 3. `GET /api/timeLostPerSection`

### What it is for
Returns how much slower the `slow` lap was than the `fast` lap in each hard-coded section.

This is a very small helper endpoint intended for frontend summary cards.

### Query params
None.

### How it works
For each section:
- compute section duration for `slow`
- compute section duration for `fast`
- return `slow - fast`

### Response shape

```json
{
  "timeLostPerSection": {
    "snake": 3684062533,
    "long": 1438238604,
    "corner": 1961693766
  }
}
```

### Field notes
- values are in nanoseconds
- positive value means the `slow` lap lost time in that section versus `fast`

### Frontend usage notes
- This is ideal for a compact bar chart or 3 KPI tiles.
- Convert to seconds in the frontend if needed: `ns / 1_000_000_000`.

---

## 4. `GET /api/brakingEfficiency`

### What it is for
Returns an overall braking-efficiency score for the `slow` lap compared with the `fast` reference lap, plus a per-section braking breakdown.

This is intended for the overall dashboard summary and deeper braking analysis cards.

### Query params
None.

### Current comparison behavior
Currently fixed to:
- `raceId = slow`
- `referenceRaceId = fast`

### How it works
For each hard-coded section:
1. load state-estimation samples inside the section window
2. detect braking-active samples using:
   - brake pressure threshold
   - or strong negative longitudinal acceleration with some brake pressure present
3. compute braking metrics such as:
   - brake start/end
   - brake duration
   - brake distance
   - entry speed
   - minimum speed
   - speed drop
   - brake pressure impulse
4. compare `slow` against `fast`
5. compute a section score
6. compute an overall weighted score across sections

### Top-level response shape

```json
{
  "brakingEfficiency": {
    "raceId": "slow",
    "referenceRaceId": "fast",
    "score": 88.91,
    "rating": "strong",
    "timeLostUnderBraking": {
      "value": 1429979110,
      "unit": "ns",
      "seconds": 1.42997911
    },
    "sectionCount": 3,
    "weakestSection": "snake",
    "sections": [
      {
        "section": "snake",
        "status": "ok",
        "score": 79.6,
        "time_lost": {
          "value": 1020014358,
          "unit": "ns",
          "seconds": 1.020014358
        },
        "penalties": {
          "distance": 0.2456,
          "minimum_speed": 0.1587,
          "effort": 0.1896
        },
        "race": {
          "brake_start": {
            "value": 1763219634010002036,
            "seconds": 1763219634.0100021
          },
          "brake_end": {
            "value": 1763219658760017836,
            "seconds": 1763219658.7600179
          },
          "active_sample_count": 428,
          "brake_duration": {
            "value": 4270020634,
            "unit": "ns",
            "seconds": 4.270020634
          },
          "brake_distance_m": 176.69,
          "entry_speed_mps": 57.33,
          "min_speed_mps": 22.02,
          "speed_drop_mps": 35.31,
          "pressure_impulse_pa_s": 7191802.09,
          "pressure_per_speed_drop": 203657.54,
          "peak_decel_mps2": 14.01
        },
        "reference": {
          "...": "same shape as race"
        }
      }
    ]
  }
}
```

### Top-level fields

| Field | Meaning |
|---|---|
| `score` | overall braking-efficiency score from `0` to `100` |
| `rating` | text label: `excellent`, `strong`, `fair`, or `needs_work` |
| `timeLostUnderBraking` | total positive braking time loss across sections |
| `sectionCount` | number of valid compared sections |
| `weakestSection` | section with the lowest braking score |

### Section fields

| Field | Meaning |
|---|---|
| `status` | `ok` or `insufficient_data` |
| `score` | braking score for that section |
| `time_lost` | positive time lost under braking vs reference |
| `penalties.distance` | penalty from using more braking distance than reference |
| `penalties.minimum_speed` | penalty from losing too much minimum speed |
| `penalties.effort` | penalty from using more brake effort for the achieved speed reduction |
| `race` | actual `slow` section metrics |
| `reference` | matching `fast` section metrics |

### Frontend usage notes
- Use `score` and `rating` on the main summary card.
- Use `timeLostUnderBraking.seconds` as the supporting KPI.
- Use `weakestSection` for callouts.
- Use `sections[]` for a modal, detail drawer, or section-by-section chart.

---

## 5. `GET /api/gripUtilization`

### What it is for
Returns an overall grip / tyre-utilization score for the `slow` lap compared with the `fast` reference lap, plus a per-section breakdown.

This is intended for the cornering/grip summary card on the frontend.

### Query params
None.

### Current comparison behavior
Currently fixed to:
- `raceId = slow`
- `referenceRaceId = fast`

### How it works
For each hard-coded section:
1. load state-estimation samples inside the section window
2. keep only cornering-active samples using thresholds on:
   - absolute lateral acceleration
   - speed
3. compute section grip metrics such as:
   - mean / peak absolute lateral acceleration
   - mean speed
   - mean / peak slip angle
   - mean / peak slip ratio
4. compare `slow` against `fast`
5. build a section score using:
   - cornering load ratio
   - corner speed ratio
   - slip-angle balance vs achieved load
   - excess combined slip penalty
6. classify each section as:
   - `underutilizing_grip`
   - `well_utilized`
   - `overdriving`

### Top-level response shape

```json
{
  "gripUtilization": {
    "raceId": "slow",
    "referenceRaceId": "fast",
    "score": 84.38,
    "rating": "fair",
    "overallStatus": "underutilizing_grip",
    "sectionCount": 3,
    "weakestSection": "long",
    "sections": [
      {
        "section": "snake",
        "status": "underutilizing_grip",
        "score": 84.79,
        "ratios": {
          "cornering_load": 0.8188,
          "corner_speed": 0.8521,
          "slip_angle": 0.6665,
          "combined_slip": 0.9878
        },
        "penalties": {
          "cornering_load": 0.1812,
          "corner_speed": 0.1479,
          "balance": 0.1522,
          "combined_slip": 0.0
        },
        "race": {
          "active_start": {
            "value": 1763219627210018552,
            "seconds": 1763219627.2100186
          },
          "active_end": {
            "value": 1763219657380017197,
            "seconds": 1763219657.3800173
          },
          "active_sample_count": 1676,
          "active_duration": {
            "value": 30169998645,
            "unit": "ns",
            "seconds": 30.169998645
          },
          "mean_abs_lateral_accel_mps2": 8.51,
          "peak_abs_lateral_accel_mps2": 12.3,
          "mean_speed_mps": 38.63,
          "mean_abs_slip_angle_rad": 0.0151,
          "peak_abs_slip_angle_rad": 0.0268,
          "mean_abs_slip_ratio_perc": 2.0,
          "peak_abs_slip_ratio_perc": 3.938
        },
        "reference": {
          "...": "same shape as race"
        }
      }
    ]
  }
}
```

### Top-level fields

| Field | Meaning |
|---|---|
| `score` | overall grip-utilization score from `0` to `100` |
| `rating` | text label: `excellent`, `strong`, `fair`, or `needs_work` |
| `overallStatus` | dominant interpretation of the lap: `underutilizing_grip`, `well_utilized`, `overdriving` |
| `sectionCount` | number of valid compared sections |
| `weakestSection` | section with the lowest grip-utilization score |

### Section fields

| Field | Meaning |
|---|---|
| `status` | `underutilizing_grip`, `well_utilized`, `overdriving`, or `insufficient_data` |
| `score` | grip-utilization score for that section |
| `ratios.cornering_load` | actual vs reference mean cornering load ratio |
| `ratios.corner_speed` | actual vs reference mean cornering speed ratio |
| `ratios.slip_angle` | actual vs reference mean slip-angle ratio |
| `ratios.combined_slip` | actual vs reference mean slip-ratio ratio |
| `penalties.cornering_load` | penalty for not reaching reference lateral load |
| `penalties.corner_speed` | penalty for lower corner speed |
| `penalties.balance` | penalty for mismatch between grip achieved and slip angle used |
| `penalties.combined_slip` | penalty for excess slip ratio |
| `race` | actual `slow` section metrics |
| `reference` | matching `fast` section metrics |

### Frontend usage notes
- Use `score` and `overallStatus` on the main grip card.
- Use `weakestSection` for callouts.
- Use section `status` values directly for text badges.
- `ratios` are useful for compact visual comparisons.

---

## Frontend Integration Recommendations

### Good overview layout
A strong overview page could map the endpoints like this:

- Lap summary: `/api/getLapTime`
- Section time loss: `/api/timeLostPerSection`
- Top speed block: `/api/topSpeed`
- Braking card: `/api/brakingEfficiency`
- Grip card: `/api/gripUtilization`

### Suggested polling / fetch pattern
These endpoints are analytics-style and do not change continuously during a single frontend session in the current demo setup. A normal page-load fetch is enough.

### Suggested formatting on frontend
- convert nanoseconds to seconds for human-readable UI
- convert top speed from `mps` to `km/h` if needed
- show scores as rounded integers or one decimal place
- show section names exactly as returned: `snake`, `long`, `corner`

### Important caveats for frontend
- Most analytics endpoints currently assume exactly `slow` vs `fast` demo comparison.
- `topSpeed` is the only endpoint that is naturally multi-race over all DB race IDs.
- `getLapTime` currently rejects `start_ns` and `end_ns`; only `segment` is supported.
- If later we generalize endpoints to accept `raceId` and `referenceRaceId`, this document will need an update.
