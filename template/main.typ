#import "@preview/paper-typoster:0.2.0": *

#show: paper-typoster.with(
  title: [Tracking Temperature Drift with Rolling Baselines],
  subtitle: [A reproducible comparison on simulated outdoor sensor streams],
  authors: [Ada Researcher · Ben Template · Chao Layout],
  affiliations: [Open Example Lab · Environmental Measurement Group],
  conference: [Field Sensing Workshop 2026],
  theme: "sky",
  // Set style: "classic" for a plain title and solid section bars.
  size: "a1-landscape",
  base-size: 26pt,
  // These fonts ship with Typst.
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  code-font: "DejaVu Sans Mono",
)

#poster-grid(
  columns: 3,
  top: poster-banner[
    *Research question.* Can a detector follow changes in ambient temperature and still catch shifts caused by a sensor fault?
  ],

  poster-section[Background][
    Low-cost temperature sensors can drift after prolonged use. A detector with a fixed reference may mistake ordinary daily warming for a fault, so field operators need a baseline that follows changing conditions.

    #textbox(
      [*Input.* Temperature sampled every five minutes from an outdoor sensor station.],
      [*Output.* Alert intervals for review alongside the reference reading.],
    )

    We evaluate the detector on simulated traces so that the time and magnitude of each fault are known.

    A late alert can leave hours of readings in doubt. A false alert costs a site visit. We track both outcomes because the same parameter change can improve one and worsen the other.
  ],

  poster-section[Study design][
    We generated 48 traces with daily cycles, local noise, and a mixture of gradual shifts and abrupt offsets. Each trace covers 24 hours.

    - *Sheltered site.* Temperature changes slowly and the daily cycle has a small amplitude.
    - *Exposed site.* Stronger sunlight causes larger fluctuations in the afternoon.

    The same fault schedule was tested on both profiles. The comparison uses the same tolerance for each detector.

    #takeaway(title: [Known fault timings])[
      Inject a gradual shift and an abrupt offset at known times. Keep the underlying reference temperature to evaluate both detection delay and baseline error.
    ]
  ],

  poster-section[Detection method][
    Let $x_t$ be the sensor reading and $b_t$ the expected temperature. The detector raises an alert when the residual stays above tolerance $tau$:

    $ abs(x_t - b_t) > tau. $

    #compare-box(
      [Estimate one baseline from an initial calibration window.],
      [Update the baseline with a rolling median of recent readings.],
      left-title: [Fixed baseline],
      right-title: [Rolling baseline],
    )

    Both methods require three consecutive samples beyond the tolerance. After raising an alert, the rolling detector holds its baseline until readings return to the expected range.
  ],

  poster-section[Evaluation][
    We use mean absolute error to compare each baseline with the simulated reference temperature, and record faults detected within ten minutes of onset.

    #textbox[
      *Replication.* Report the sampling interval, window length, and tolerance together. A change to any of these parameters can change both the number of false alerts and the detection delay.
    ]

    Mean absolute error is reported across traces. The early-detection rate uses only faults with an observable interval of at least ten minutes.

    #takeaway(title: [Check false alerts])[
      Measure alert intervals during fault-free periods separately. This identifies detectors that react quickly to injected faults but also interrupt normal operation.
    ]
  ],

  poster-section[Illustrative results][
    #stat-strip(
      metric([48], [traces]),
      metric([12%], [lower error]),
      metric([82%], [early detection]),
    )

    #figure(
      table(
        columns: (1.15fr, 1fr, 1fr),
        table.header([Site], [Fixed], [Rolling]),
        [Sheltered], [0.42 °C], [0.40 °C],
        [Exposed], [0.57 °C], [0.48 °C],
        [Aggregate], [0.50 °C], [0.44 °C],
      ),
      caption: [Mean absolute error against the simulated reference.],
    )

    The exposed profile shows the largest reduction because its afternoon fluctuations make the initial calibration less representative of later readings.
  ],

  poster-section[Conclusions][
    #takeaway(title: [Finding])[
      In the synthetic trial, the rolling median reduced baseline error while retaining early detection for most simulated faults.
    ]

    The trial uses a known fault schedule. Field validation should include maintenance logs and longer records under different weather conditions.

    A follow-up study can vary the window length and tolerance to compare detection delay with the number of alerts operators need to review.

    #textbox[
      *Field protocol.* Pair each test sensor with a calibrated reference. Record cleaning, maintenance, and battery changes so labelers can identify discontinuities during review.
    ]
  ],
)
