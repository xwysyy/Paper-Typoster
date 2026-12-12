#import "../paper-typoster.typ": *
#import "poster.typ": example-fonts

#let style-input(key) = {
  let value = sys.inputs.at(key, default: "auto")
  if value == "auto" { auto } else { value }
}

#show: paper-typoster.with(
  ..example-fonts,
  theme: sys.inputs.at("theme", default: "sky"),
  style: sys.inputs.at("style", default: "clean"),
  title-style: style-input("title-style"),
  header-style: style-input("header-style"),
  size: "a1-landscape",
  paper: (width: 24in, height: 13.25in),
  title: [Can a Sample Catch a Sensor Drift?],
  subtitle: [Visual calibration study · Synthetic field trial],
  authors: [Ada Researcher · Ben Template],
  affiliations: [Open Example Lab],
)

#poster-grid(
  columns: 2,
  gutter: 0.4in,
  top: stat-strip(
    metric([48], [sensor traces]),
    metric([5 min], [sampling interval]),
    metric([12%], [illustrated error reduction]),
  ),

  poster-section[Sampling][
    We compared two ways of estimating the reference reading in a network of simulated outdoor sensors.

    #compare-box(
      [Uses the full recording to estimate a fixed reference.],
      [Updates the reference as each new window arrives.],
      left-title: [Fixed baseline],
      right-title: [Rolling baseline],
    )

    #textbox([*Input.* One reading per sensor.], [*Output.* An estimate of drift.])

    The detector converts samples -> alerts. It keeps a reading when `error <= limit`.

    ```text
    sample -> update(window)
    if error <= limit:
        keep(sample)
    ```
  ],

  poster-section[Validation][
    #takeaway(title: [Main finding])[
      The rolling baseline reduces absolute error in this illustrative trial, with the strongest change at the exposed station.
    ]

    #figure(
      table(
        columns: (1.2fr, 1fr, 1fr),
        table.header([Station], [Fixed], [Rolling]),
        [Sheltered], [0.42 °C], [0.40 °C],
        [Exposed], [0.57 °C], [0.48 °C],
        [Aggregate], [0.50 °C], [0.44 °C],
      ),
      caption: [Mean absolute error relative to a reference sensor.],
    )

    The exposed station warms faster in the afternoon. Report error by time of day to see when a fixed baseline stops tracking the reference.

    In the next trial, hold the sampling interval constant and compare shorter and longer windows at both sites.
  ],
)
