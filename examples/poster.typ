#import "../paper-typoster.typ": *
#import "shared.typ": example-fonts, example-title, example-grid

#show: paper-typoster.with(
  ..example-title,
  ..example-fonts,
  theme: "sky",
  style: "clean",
  size: "48x36",
  left-logo: image("figures/example-university.svg", height: 2.9in),
  right-logo: image("figures/posterconf.svg", height: 2.9in),
)

#example-grid(themes.sky)
