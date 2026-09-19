# Install-year sweep: how years are parsed

The sweep in `analysis/animations.py` reads `install_raw` (milliseconds since 1970) and, where
that is blank, falls back to the year text inside `install_field`.

Rules, in order:

1. `install_class` decides the bucket first: `ole_1899_12_30`, `unix_1970`, `far_future`
   (2999 / 9999), `precise`, `year_only_jan1`, `decade_jan1`.
2. For the sweep only the calendar year matters; `precise` and 1 January dates use that year.
3. Classes `far_future` and any year before 1900 are drawn in their own class, never as a bar
   between 1900 and the present. Mixing them into the timeline is what the first version of the
   sweep got wrong.
