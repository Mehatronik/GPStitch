"""External GPX rendering with video that has no GoPro telemetry."""

import shlex
from unittest.mock import MagicMock

import pytest


@pytest.mark.parametrize("has_gps,expected_gpx_only", [(False, True), (True, False), (None, False)])
def test_gpx_timestamps_respects_video_metadata(monkeypatch, has_gps, expected_gpx_only):
    from gpstitch.models.schemas import FileInfo, FileRole, VideoMetadata
    from gpstitch.services import file_manager
    from gpstitch.services.renderer import generate_cli_command

    metadata = None
    if has_gps is not None:
        metadata = VideoMetadata(
            width=2560, height=1440, duration_seconds=60, frame_count=1800, frame_rate=30, has_gps=has_gps
        )
    video = FileInfo(
        filename="video.mp4",
        file_path="C:/video with spaces.mp4",
        file_type="video",
        role=FileRole.PRIMARY,
        video_metadata=metadata,
    )
    track = FileInfo(
        filename="track.gpx", file_path="C:/track with spaces.gpx", file_type="gpx", role=FileRole.SECONDARY
    )
    manager = MagicMock()
    manager.get_files.return_value = [video, track]
    manager.get_primary_file.return_value = video
    manager.get_secondary_file.return_value = track
    monkeypatch.setattr(file_manager, "file_manager", manager)
    command, _ = generate_cli_command(
        "session", "C:/output.mp4", layout="default-3840x2160", video_time_alignment="gpx-timestamps"
    )
    args = shlex.split(command)
    assert ("--use-gpx-only" in args) is expected_gpx_only
    assert ("--gpx-merge" in args) is not expected_gpx_only
    assert "--video-time-start" not in args
    assert args[args.index("--gpx") + 1] == "C:/track with spaces.gpx"


def test_font_fallback_does_not_return_nonexistent_foreign_absolute_path(monkeypatch):
    from gpstitch.services import renderer

    monkeypatch.setattr(renderer, "_FONTS_TO_TRY", ["/missing/DejaVuSans.ttf", "Arial"])
    monkeypatch.setattr("gopro_overlay.font.load_font", lambda name: object())
    assert renderer._find_available_font() == ("Arial", 0)
