#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)
#poster-grid(columns: 2,
  poster-section[Gutter intrusion][
    #place(top + left, dx: 100% + 10pt, dy: 12pt, rect(width: 16pt, height: 10pt, fill: black, stroke: none))
    This body has text and a mark that escapes into the gutter.
  ],
  poster-section[Neighbor][This neighboring section contributes visible text.],
)
