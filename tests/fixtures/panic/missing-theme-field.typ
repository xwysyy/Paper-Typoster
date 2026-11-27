#import "../../../paper-typoster.typ": *
#let mode = sys.inputs.at("mode", default: "missing")
#let palette = (
  sea: black,
  sky: silver,
  skyll: luma(247),
  paper: white,
) + if mode == "none" { (page-fill: none) } else if mode == "auto" { (page-fill: auto) } else { (:) }
#show: paper-typoster.with(theme: palette)
Poster
