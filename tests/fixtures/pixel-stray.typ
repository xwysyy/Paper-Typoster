#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)
#place(top + left, dx: 144pt, dy: 500pt, rect(width: 40pt, height: 20pt, fill: black, stroke: none))
#poster-grid(columns: 1,
  poster-section[Measured][This content is covered by its column telemetry.],
)
