# Viofo customizations

These additions are implemented in GPStitch's runtime-patch layer. A stock
`gopro-overlay==0.129.0` installation is sufficient: no editing `site-packages`
is needed. The server applies the patches for preview; `gpstitch-dashboard`
applies the same patches before the final-render script loads.

## GPX gradient

GPX imports now populate missing `Entry.grad` values from altitude change divided
by horizontal cumulative route distance, multiplied by 100. The Gradient metric
uses this value with Units set to None; a separate text label can display `%`.

The default averaging window is **150 metres**, matching the existing customized
installation. To change it, set this variable before launching GPStitch:

```powershell
$env:GPSTITCH_GPX_GRADIENT_WINDOW_METRES = "100"
gpstitch
```

Alternatively put `GPSTITCH_GPX_GRADIENT_WINDOW_METRES=100` in `.env`. Restart the
server after changing it. The same environment reaches the rendering subprocess.

The window is centered on each point and extends to the nearest recorded points
at least half a window to either side. It can therefore slightly exceed the
configured length. At track ends, at least half a window must be available.
Altitude values themselves are not smoothed, and existing gradient values are
preserved. Accuracy remains limited by the input positions and elevations.

This feature needs elevation-bearing GPX data. The tested Viofo freeGPS sample
contained position, time, speed and heading, but no recorded altitude; native
freeGPS imports cannot provide a meaningful elevation-derived gradient alone.

## Time Elapsed

Choose **Time Elapsed** under Text widgets. It displays time since the video
start as `HH:MM:SS`, includes stops, and supports font size, colour, outline,
alignment and position. Hours can exceed 24. Missing timestamps display
`--:--:--`. The XML component type is `elapsed_time`.

## Viofo templates

`src/gpstitch/templates` contains the original XML layouts and their canvas metadata:

- `Viofo_Template`: journey map, moving map and date/time.
- `Viofo_Grad_Alt_Template`: altitude, gradient and trip distance.
- `Viofo_TripTime_Only_Template`: elapsed trip time, at 2556 × 1370.

On first startup, bundled templates are copied into the configured templates
directory (normally `~/.gpstitch/templates`). Existing files are never replaced;
hidden per-template markers prevent deleted examples from reappearing. To import
an example again manually, use its packaged XML and the canvas dimensions in its
JSON metadata (2560 × 1440 for the first two templates).

The layouts are preserved as saved; Time Elapsed can be added in the editor.
Route matching and elevation-lookup scripts used to prepare a particular trip
are separate data-processing tools and are not part of the rendering changes.

After installing this checkout, start it with `uv run gpstitch`. The older pipx
installation remains separate unless explicitly reinstalled from this checkout.
