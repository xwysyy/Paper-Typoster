#import "../../paper-typoster.typ": *

#show: paper-typoster.with(title: [Two Header Styles], theme: "sunset", header-style: "open")
#poster-grid(
  columns: 2,
  poster-section[Open header][Inherits the global style.],
  poster-section([Bar header], [Uses an explicit style.], header-style: "bar"),
)
