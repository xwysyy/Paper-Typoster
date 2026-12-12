// Palette order is shared by all presets and the custom theme validator.
#let _palette(sea, sky, skyll, paper, page-fill: white) = (
  sea: rgb(sea), sky: rgb(sky), skyll: rgb(skyll),
  paper: rgb(paper), page-fill: page-fill,
)

#let themes = (
  sky: _palette("#3b60a0", "#bdd0f1", "#f4f9ff", "#f5f6f8"),
  sunset: _palette("#970014", "#D8A6A2", "#FFF8F6", "#f5f6f8", page-fill: rgb("#fffefd")),
  forest: _palette("#1f5d45", "#a8d5ba", "#f5fbf7", "#f7faf8"),
  midnight: _palette("#1f2a44", "#8fa8d8", "#f7faff", "#f7f8fb"),
  violet: _palette("#5a3e85", "#c7b7e8", "#faf7ff", "#f8f6fb"),
  graphite: _palette("#31343a", "#b9c0c9", "#f8f9fa", "#f7f7f5"),
)
#let (sea, sky, skyll, paper, ..) = themes.sky
#let _theme-state = state("paper-typoster-theme", themes.sky)

#let _resolve-theme(theme) = {
  if type(theme) == str {
    if theme in themes { return themes.at(theme) }
    panic("unknown Paper-Typoster theme " + repr(theme) + "; choose from " + themes.keys().join(", "))
  }
  if type(theme) != dictionary {
    panic("Paper-Typoster theme must be a string name or a dictionary")
  }
  for field in themes.sky.keys() {
    if field not in theme {
      panic("Paper-Typoster theme dictionary is missing field `" + field + "`")
    }
    if type(theme.at(field)) != color {
      panic("Paper-Typoster theme field `" + field + "` requires a color")
    }
  }
  theme
}

// Keep CJK counters clear with true bold. Non-weak gaps preserve adjacent Latin word spaces.
#let _bold-run(body, fill: none) = {
  set text(fill: fill) if fill != none
  h(0.05em)
  text(size: 1.1em, weight: 700, tracking: 0.03em, baseline: 0.035em, body)
  h(0.05em)
}
#let red(body) = text(fill: rgb("#9c1d11"), body)
#let bred(body) = _bold-run(body, fill: rgb("#9c1d11"))
#let yellow(body) = text(fill: rgb("#d9ad20"), body)
#let byellow(body) = _bold-run(body, fill: rgb("#d9ad20"))
