#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  footer-center: [A legitimate footer],
)
#poster-grid(columns: 1,
  poster-section[Margin escape][
    #place(top + left, dx: -48pt, dy: 25pt, rect(width: 20pt, height: 5pt, fill: black, stroke: none))
    This body has visible content and a mark that escapes into the outside margin.
  ],
)
