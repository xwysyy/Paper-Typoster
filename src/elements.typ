// Shared typography and semantic poster components.
#import "themes.typ": _bold-run, _theme-state, sea, sky, skyll, paper

#let _heading-font = ("Libertinus Sans", "Noto Sans CJK SC")
#let _code-font = ("Maple Mono", "Noto Sans Mono CJK SC")
#let _heading-font-state = state("paper-typoster-heading-font", _heading-font)

#let paper-typoster-elements(
  doc, code-font: _code-font, t-sea: sea, t-sky: sky, t-skyll: skyll, t-paper: paper,
) = [
  #show strong: it => _bold-run(it.body)
  #set list(
    marker: (text(fill: t-sea, [❖]), text(fill: t-sky, [⬦]), text(fill: t-sky, [–])),
    spacing: 1.2em, indent: 0.5em, body-indent: 0.8em,
  )
  #set enum(spacing: 1.2em, indent: 0.5em)
  // Synthetic CJK italic must skew each character separately.
  #show emph: it => {
    let parts = if it.body.has("text") { it.body.text } else { (it.body,) }
    for part in parts { box(skew(ax: -8deg, part)) }
  }
  #set figure(gap: 0.45em)
  #show figure.caption: set text(size: 0.78em, fill: luma(100))
  #show figure.where(kind: table): set figure.caption(position: top)
  #show figure.where(kind: table): set figure(gap: 0.3em)
  #show link: underline
  #show link: set text(fill: t-sea)

  // The private feature tag survives measure(). Disable contextual alternates
  // so programming fonts and the arrow rule both preserve literal code.
  #show raw: set text(font: code-font, features: (PTCG: 1, calt: 0))
  #show raw.where(block: true): it => {
    set text(size: 0.9em)
    block(width: 100%, height: auto, fill: t-skyll, inset: 0.6em, radius: 0.5em, it)
  }
  #show raw.where(block: false): it => box(
    fill: t-skyll, inset: (x: 0.3em), outset: (y: 0.2em), radius: 0.3em, it,
  )
  // Longest first. In markup, Typst may have converted -- to an en dash.
  #let arrows = (
    "<==>": [$arrow.l.r.double.long$], "<=>": [$<=>$],
    "-->": [$-->$], "–>": [$-->$], "<--": [$<--$], "<–": [$<--$],
    "==>": [$==>$], "<==": [$arrow.l.double.long$], "|->": [$|->$],
    "->": [$->$], "<-": [$<-$], "=>": [$=>$], "<=": [$arrow.l.double$],
  )
  #show regex(arrows.keys().map(key => key.replace("|", "[|]")).join("|")): it => context {
    if text.features.at("PTCG", default: 0) == 1 { it } else { arrows.at(it.text) }
  }

  #set table(
    stroke: none, inset: (x: 0.6em, y: 0.42em), align: center,
    fill: (x, y) => if y == 0 { t-sea } else if calc.even(y) { t-skyll },
  )
  #set table.hline(stroke: 0.5pt + t-sea.lighten(30%))
  #show table.cell.where(y: 0): set text(t-paper, weight: "bold")
  #doc
]

#let info(something, description) = [
  *#something* #h(1fr) *#description*\
]

// A wider natural measurement is fine if the content wraps to its slot.
#let _overflows-x(body, bounded, width) = {
  let natural = measure(body)
  natural.width > width + 0.01pt and calc.abs(bounded.height - natural.height) <= 0.01pt
}

// Keep probes out of the flow. Only the placed card exports metadata.
#let _card-probe(component, index, body) = place(top + left, layout(inner => {
  if _overflows-x(body, measure(body, width: inner.width), inner.width) {
    let pos = here().position()
    [#metadata((
      schema: "paper-typoster-card-overflow/v2", component: component, card_index: index + 1,
      page: pos.page, x_pt: pos.x.pt(), y_pt: pos.y.pt(),
    )) <paper-typoster-card-overflow>]
  }
}))

#let _card-row(component, bodies, gutter, inset, radius, fill, width: 100%) = block(
  width: width, breakable: false,
  layout(size => {
    // An unconstrained measure has no usable width for a fractional grid.
    if size.width == 0pt or size.width.pt() == calc.inf { return }
    let gap = gutter.to-absolute()
    let count = bodies.len()
    let cell-width = (size.width - gap * (count - 1)) / count
    if cell-width <= 0pt { panic(component + ": gutter leaves no space for the cards") }
    let card = block.with(width: cell-width, inset: inset, radius: radius, fill: fill, clip: true)
    let height = calc.max(..bodies.map(body => measure(card(height: auto, align(top, body))).height))
    let cells = bodies.enumerate().map(((index, body)) => {
      let probe = _card-probe(component, index, body)
      card(height: height, align(top, probe + body))
    })
    grid(columns: (1fr,) * count, column-gutter: gap, ..cells)
  }),
)

#let textbox(inset: 0.8em, radius: 0.4em, width: 100%, gutter: 0.6em, ..bodies) = context {
  let fill = _theme-state.get().skyll
  let bodies = bodies.pos()
  if bodies.len() == 0 { panic("textbox requires at least one body") }
  if bodies.len() == 1 {
    block(width: width, fill: fill, inset: inset, radius: radius, bodies.first())
  } else {
    _card-row("textbox", bodies, gutter, inset, radius, fill, width: width)
  }
}

#let _require-content(component, field, body) = {
  if body == none or body == [] or (type(body) == str and body.trim() == "") {
    panic(component + " requires nonempty " + field)
  }
}

#let _titled(t, title, body, rule: false) = {
  if title != none {
    let heading = text(font: _heading-font-state.get(), weight: 700, fill: t.sea, title)
    block(below: if rule { 0.28em } else { 0.35em }, heading)
    if rule { block(above: 0pt, below: 0.38em, line(length: 100%, stroke: 0.5pt + t.sky)) }
  }
  body
}

#let poster-banner(body, accent: true, inset: 0.85em, radius: 0.4em) = context {
  let t = _theme-state.get()
  let stroke = if accent { (left: 0.22em + t.sea) } else {
    (top: 0.5pt + t.sky, bottom: 0.5pt + t.sky)
  }
  block(width: 100%, fill: t.skyll, stroke: stroke, inset: inset, radius: radius, body)
}

#let takeaway(body, title: none, inset: 0.8em, radius: 0.35em) = {
  _require-content("takeaway", "body", body)
  context {
    poster-banner(_titled(_theme-state.get(), title, body), inset: inset, radius: radius)
  }
}

#let compare-box(
  left, right, left-title: none, right-title: none,
  gutter: 0.55em, inset: 0.8em, radius: 0.4em,
) = {
  if left == none or right == none { panic("compare-box requires both left and right bodies") }
  context {
    let t = _theme-state.get()
    let card = _titled.with(t, rule: true)
    let cards = (card(left-title, left), card(right-title, right))
    _card-row("compare-box", cards, gutter, inset, radius, t.skyll)
  }
}

#let _metric-tag() = none
#let metric(value, label) = {
  _require-content("metric", "value", value)
  _require-content("metric", "label", label)
  (tag: _metric-tag, value: [#value], label: [#label])
}

#let _metric-width(field, body) = {
  let size = measure(box(body))
  if size.width <= 0pt or size.height <= 0pt { panic("metric requires a measurable " + field) }
  size.width
}

#let stat-strip(gutter: 0.55em, inset: 0.7em, radius: 0.4em, ..metrics) = {
  let entries = metrics.pos()
  if entries.len() == 0 { panic("stat-strip requires at least one metric") }
  for entry in entries {
    if type(entry) != dictionary or entry.at("tag", default: none) != _metric-tag {
      panic("stat-strip entries must be created with metric(value, label)")
    }
  }
  context {
    let t = _theme-state.get()
    let heading = text.with(font: _heading-font-state.get())
    let tiles = entries.map(entry => {
      let value(scale) = heading(weight: 700, size: 1.9em * scale, fill: t.sea, entry.value)
      let label = heading(size: 0.95em, entry.label)
      let natural = _metric-width("value", value(1))
      let _ = _metric-width("label", label)
      layout(size => {
        block(below: 0.28em, value(calc.clamp(size.width / natural, 0.6, 1.0)))
        label
      })
    })
    _card-row("stat-strip", tiles, gutter, inset, radius, t.skyll)
  }
}
