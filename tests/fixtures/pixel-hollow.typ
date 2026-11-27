#import "../../paper-typoster.typ": *

#show: paper-typoster.with(
  paper: (width: 640pt, height: 680pt),
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
)
#poster-grid(columns: 1,
  poster-section[Empty card][
    #textbox[#block(height: 120pt)]
  ],
)
