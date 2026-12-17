"""Calculate GPX gradients without modifying the installed gopro-overlay package."""

import math
from bisect import bisect_left, bisect_right
from functools import wraps


def _distance_metres(a, b) -> float:
    latitude_1, latitude_2 = math.radians(a.lat), math.radians(b.lat)
    haversine = (
        math.sin((latitude_2 - latitude_1) / 2) ** 2
        + math.cos(latitude_1) * math.cos(latitude_2) * math.sin(math.radians(b.lon - a.lon) / 2) ** 2
    )
    return 12_742_000.0 * math.asin(math.sqrt(min(1.0, max(0.0, haversine))))


def apply_smoothed_gradients(points, units, window_metres: float = 150.0) -> None:
    """Set missing Entry.grad values to percent rise over horizontal route distance.

    Use points at least half a window on either side, where available. At track
    ends a shortened window is accepted if it spans at least half the distance.
    This preserves the installed customization, including sea-level elevations.
    Altitude itself and existing gradient readings are not changed.
    """
    if not math.isfinite(window_metres) or window_metres <= 0:
        raise ValueError("Gradient window must be a positive finite distance")
    if len(points) < 2:
        return
    cumulative = [0.0]
    for previous, current in zip(points, points[1:], strict=False):
        cumulative.append(cumulative[-1] + _distance_metres(previous.point, current.point))

    half_window = window_metres / 2
    for index, point in enumerate(points):
        if point.alt is None or point.grad is not None:
            continue
        left = max(0, min(index, bisect_right(cumulative, cumulative[index] - half_window) - 1))
        right = min(len(points) - 1, bisect_left(cumulative, cumulative[index] + half_window))
        start, end = points[left], points[right]
        distance = cumulative[right] - cumulative[left]
        if start.alt is None or end.alt is None or distance < half_window:
            continue
        gain = (end.alt - start.alt).to(units.m).magnitude
        point.update(grad=units.Quantity(gain / distance * 100.0, units.dimensionless))


def patch_gpx_gradients() -> None:
    """Apply in the preview server and the dashboard rendering subprocess."""
    from gopro_overlay import gpx

    if getattr(gpx.gpx_to_timeseries, "_ts_gradient_patched", False):
        return
    original = gpx.gpx_to_timeseries

    @wraps(original)
    def gpx_to_timeseries(points, units):
        from gpstitch.config import settings

        timeseries = original(points, units)
        apply_smoothed_gradients(timeseries.items(), units, settings.gpx_gradient_window_metres)
        return timeseries

    gpx_to_timeseries._ts_gradient_patched = True
    gpx.gpx_to_timeseries = gpx_to_timeseries
