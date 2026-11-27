#import "@preview/paper-typoster:0.2.0": *

#show: paper-typoster.with(
  title: [Measuring Soil Moisture After Rain],
  subtitle: [An illustrative field study],
  authors: [Ada Researcher · Ben Example],
  size: "a1-landscape",
  theme: "forest",
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  code-font: "DejaVu Sans Mono",
)

#poster-grid(
  columns: 3,
  poster-section[Question][How quickly does soil moisture drop after a storm?],
  poster-section[Method][Record hourly readings at two depths for one week.],
  poster-section[Finding][
    #takeaway[The surface layer dried sooner than the deeper layer.]
  ],
)
