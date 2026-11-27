#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  title: [An Overfull Poster],
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)
#poster-grid(columns: 1, top: poster-banner[The bands are still accounted for.],
  poster-section[Too tall][
    #rect(width: 100%, height: 590pt, fill: silver)
    This section exceeds the remaining height.
  ],
)
