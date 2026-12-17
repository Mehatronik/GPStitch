"""Regression tests for the Viofo GPX gradient and elapsed-time additions."""

import datetime
import gzip
import math

import pytest
from gopro_overlay.entry import Entry
from gopro_overlay.point import Point
from gopro_overlay.units import units
from PIL import Image, ImageDraw, ImageFont

from gpstitch.patches.elapsed_time_patches import elapsed_time_text, patch_elapsed_time_widget
from gpstitch.patches.gradient_patches import apply_smoothed_gradients, patch_gpx_gradients


def points_for_slope(grade, count=31, step=10):
    return [
        Entry(
            datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC) + datetime.timedelta(seconds=i),
            point=Point(math.degrees(i * step / 6_371_000), 0),
            alt=units.Quantity(grade * i * step / 100, units.m),
        )
        for i in range(count)
    ]


@pytest.mark.parametrize("window", [50, 100, 150])
@pytest.mark.parametrize("grade", [-10, 0, 10])
def test_gradient_including_zero_altitude_and_track_ends(window, grade):
    points = points_for_slope(grade)
    original_altitudes = [p.alt for p in points]
    apply_smoothed_gradients(points, units, window)
    assert all(p.grad.magnitude == pytest.approx(grade) for p in points)
    assert [p.alt for p in points] == original_altitudes


def test_gradient_handles_stops_short_tracks_and_missing_altitude():
    stopped = [Entry(None, point=Point(0, 0), alt=units.Quantity(i, units.m)) for i in range(3)]
    apply_smoothed_gradients(stopped, units)
    assert all(p.grad is None for p in stopped)
    short = points_for_slope(10, count=3)
    apply_smoothed_gradients(short, units)
    assert all(p.grad is None for p in short)
    points = points_for_slope(10)
    points[15].update(alt=None)
    points[16].update(grad=units.Quantity(7))
    apply_smoothed_gradients(points, units)
    assert points[15].grad is None
    assert points[16].grad.magnitude == 7


def test_gradient_patch_loads_plain_and_compressed_gpx(tmp_path, monkeypatch):
    from gopro_overlay import gpx

    from gpstitch.config import settings

    monkeypatch.setattr(settings, "gpx_gradient_window_metres", 50.0)
    patch_gpx_gradients()
    original = gpx.gpx_to_timeseries
    patch_gpx_gradients()
    assert gpx.gpx_to_timeseries is original
    xml = '<gpx version="1.1" creator="test"><trk><trkseg>'
    for i, p in enumerate(points_for_slope(10)):
        xml += f'<trkpt lat="{p.point.lat}" lon="0"><ele>{i}</ele><time>{p.dt.isoformat()}</time></trkpt>'
    xml += "</trkseg></trk></gpx>"
    for name in ["track.gpx", "track.gpx.gz"]:
        path = tmp_path / name
        path.write_bytes(gzip.compress(xml.encode()) if name.endswith(".gz") else xml.encode())
        series = gpx.load_timeseries(path, units)
        assert len(series) == 31
        assert series.items()[15].grad.magnitude == pytest.approx(10)
        assert series.items()[0].alt.magnitude == 0


@pytest.mark.parametrize(
    ("millis", "expected"),
    [
        (None, "--:--:--"),
        (float("nan"), "--:--:--"),
        (-1, "00:00:00"),
        (0, "00:00:00"),
        (59999, "00:00:59"),
        (60000, "00:01:00"),
        (4530000, "01:15:30"),
        (90000000, "25:00:00"),
    ],
)
def test_elapsed_time_format(millis, expected):
    entry = Entry(None, timestamp=units.Quantity(millis) if millis is not None else None)
    assert elapsed_time_text(entry) == expected


def test_elapsed_widget_editor_roundtrip_and_rendering():
    from gopro_overlay import layout_xml

    from gpstitch.services.widget_registry import widget_registry
    from gpstitch.services.xml_converter import xml_converter

    patch_elapsed_time_widget()
    method = layout_xml.Widgets.create_elapsed_time
    patch_elapsed_time_widget()
    assert layout_xml.Widgets.create_elapsed_time is method
    assert widget_registry.get_metadata("elapsed_time").name == "Time Elapsed"
    xml = '<layout><component type="elapsed_time" x="5" y="5" size="20" /></layout>'
    saved = xml_converter.layout_to_xml(xml_converter.xml_to_layout(xml))
    assert xml_converter.xml_to_layout(saved).widgets[0].type == "elapsed_time"
    current = Entry(None, timestamp=units.Quantity(0))
    widgets = layout_xml.layout_from_xml(saved, None, None, ImageFont.load_default(), None)(lambda: current)
    images = []
    for millis in [0, 4530000]:
        current.update(timestamp=units.Quantity(millis))
        image = Image.new("RGBA", (300, 70))
        for widget in widgets:
            widget.draw(image, ImageDraw.Draw(image))
        assert image.getbbox() is not None
        images.append(image.tobytes())
    assert images[0] != images[1]


def test_gradient_window_environment_and_validation(tmp_path, monkeypatch):
    from pydantic import ValidationError

    from gpstitch.config import Settings

    monkeypatch.setenv("GPSTITCH_GPX_GRADIENT_WINDOW_METRES", "50")
    assert Settings(temp_dir=tmp_path, templates_dir=tmp_path).gpx_gradient_window_metres == 50
    for value in [0, -1, float("nan"), float("inf")]:
        with pytest.raises(ValidationError):
            Settings(temp_dir=tmp_path, templates_dir=tmp_path, gpx_gradient_window_metres=value)
