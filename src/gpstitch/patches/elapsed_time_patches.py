"""Add the elapsed-time layout component to a stock gopro-overlay installation."""

import math


def elapsed_time_text(entry) -> str:
    """Format video-relative milliseconds as HH:MM:SS, including stops."""
    timestamp = entry.timestamp
    if timestamp is None or not math.isfinite(timestamp.magnitude):
        return "--:--:--"
    seconds = max(0, int(timestamp.magnitude / 1000))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def patch_elapsed_time_widget() -> None:
    from gopro_overlay import layout_xml
    from gopro_overlay.layout_components import text
    from gopro_overlay.layout_xml_attribute import allow_attributes

    if getattr(layout_xml.Widgets, "_ts_elapsed_time_patched", False):
        return

    @allow_attributes({"x", "y", "size", "align", "cache", "rgb", "outline", "outline_width"})
    def create_elapsed_time(self, element, entry, **kwargs):
        return text(
            at=layout_xml.at(element),
            value=lambda: elapsed_time_text(entry()),
            font=self._font(element, "size", d=16),
            align=layout_xml.attrib(element, "align", d="left"),
            cache=layout_xml.battrib(element, "cache", d=True),
            fill=layout_xml.rgbattr(element, "rgb", d=(255, 255, 255)),
            stroke=layout_xml.rgbattr(element, "outline", d=(0, 0, 0)),
            stroke_width=layout_xml.iattrib(element, "outline_width", d=2),
        )

    layout_xml.Widgets.create_elapsed_time = create_elapsed_time
    layout_xml.Widgets._ts_elapsed_time_patched = True
