#import "../paper-typoster.typ": *

#show: paper-typoster.with(
  title: [Layout Probe Poster],
  subtitle: [Uneven columns in order-preserving v2 telemetry],
  authors: [Example Author],
  affiliations: [Example Institute],
  conference: [Probe],
  theme: "sky",
  size: "48x36",
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)

#poster-grid(
  columns: 3,
  id: "probe",

  poster-section[Long Setup][
    #lorem(55)
    #v(0.25em)
    #rect(width: 100%, height: 5.6in, fill: luma(225))
  ],

  poster-section[Compact Summary][
    #lorem(22)
  ],

  poster-section[Large Evidence][
    #rect(width: 100%, height: 6.2in, fill: luma(220))
    #v(0.25em)
    #lorem(35)
  ],

  poster-section[Method Notes][
    #lorem(38)
    #v(0.25em)
    #rect(width: 100%, height: 3.7in, fill: luma(232))
  ],

  poster-section[Small Result][
    #lorem(18)
  ],

  poster-section[Diagnostics][
    #rect(width: 100%, height: 4.6in, fill: luma(228))
    #v(0.25em)
    #lorem(32)
  ],

  poster-section[Short Note][
    #lorem(16)
  ],

  poster-section[Takeaway][
    #lorem(24)
  ],
)
