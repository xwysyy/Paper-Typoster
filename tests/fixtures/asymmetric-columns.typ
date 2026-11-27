#import "../../paper-typoster.typ": *

#show: paper-typoster.with(title: [Asymmetric Columns], size: "a1-landscape", footer-center: [Layout fixture])
#poster-grid(
  columns: (1fr, 1.35fr, 1fr),
  balance: "min-range",
  top: poster-banner[Measure each section at each distinct column width.],
  bottom: poster-banner(accent: false)[Keep the sections in reading order.],
  poster-section[Question][#lorem(34)],
  poster-section[Method][#lorem(84)],
  poster-section[Setup][#lorem(53)],
  poster-section[Results][#lorem(127)],
  poster-section[Discussion][#lorem(67)],
  poster-section[Next steps][#lorem(37)],
)
