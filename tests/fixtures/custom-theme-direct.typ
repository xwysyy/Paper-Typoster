#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  theme: (
    sea: rgb("#10194d"),
    sky: rgb("#9ea7d6"),
    skyll: rgb("#f4f5fc"),
    paper: white,
    page-fill: rgb("#fffefa"),
  ),
)
#poster-grid(columns: 1, top: poster-banner[Custom theme],
  poster-section[Immutable measurement][
    #takeaway(title: [Finding])[The second trace reproduced the first.]
  ],
)
