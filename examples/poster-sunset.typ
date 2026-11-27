#import "../paper-typoster.typ": *
#import "poster.typ": example-fonts, example-title, example-grid

#show: paper-typoster.with(
  ..example-title,
  ..example-fonts,
  theme: "sunset",
  header-style: "open",
  size: "48x36",
  left-logo: image("figures/example-university-sunset.svg", height: 2.9in),
  right-logo: image("figures/posterconf-sunset.svg", height: 2.9in),
)

#example-grid(themes.sunset)
