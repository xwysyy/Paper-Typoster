#import "../../paper-typoster.typ": *

#show: paper-typoster.with(title: [Portrait A0], size: "a0")
#poster-grid(
  columns: 2,
  poster-section[Setup][#lorem(60)],
  poster-section[Measurement][#lorem(70)],
)
