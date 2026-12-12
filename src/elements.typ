// Shared show-chain and semantic poster components.

#import "themes.typ": _bold-run, _theme-state, sea, sky, skyll, paper

#let _heading-font-state = state("paper-typoster-heading-font", ("Libertinus Sans", "Noto Sans CJK SC"))

#let paper-typoster-elements(
  doc,
  code-font: ("Maple Mono", "Noto Sans Mono CJK SC"),
  t-sea: sea,
  t-sky: sky,
  t-skyll: skyll,
  t-paper: paper,
) = [
  // Bold enhancement (recipe in themes.typ `_bold-run`)
  #show strong: it => _bold-run(it.body)

  // List style
  #set list(
    marker: (text(fill: t-sea, [❖]), text(fill: t-sky, [⬦]), text(fill: t-sky, [–])),
    spacing: 1.2em,
    indent: 0.5em,
    body-indent: 0.8em,
  )
  #set enum(spacing: 1.2em, indent: 0.5em)

  // Italic — per-character synthetic skew for CJK
  #show emph: it => {
    if type(it.body) == content and it.body.has("text") {
      for c in it.body.text {
        box(skew(ax: -8deg, c))
      }
    } else {
      box(skew(ax: -8deg, it.body))
    }
  }

  // Figure captions and tighter spacing above tables.
  #set figure(gap: 0.45em)
  #show figure.caption: set text(size: 0.78em, fill: luma(100))

  #show figure.where(kind: table): set figure.caption(position: top)
  #show figure.where(kind: table): set figure(gap: 0.3em)

  // Use a private feature tag as a style marker for raw text. Unlike a
  // state update, the scoped marker is visible when measuring content.
  // Disable contextual alternates so programming fonts show the source glyphs.
  #show raw: set text(font: code-font, features: (PTCG: 1, calt: 0))
  #show raw.where(block: true): it => {
    set text(size: 0.9em)
    block(
      width: 100%,
      height: auto,
      fill: t-skyll,
      inset: 0.6em,
      radius: 0.5em,
      it
    )
  }
  // Paint the inline chip with outset to preserve baseline and line height.
  #show raw.where(block: false): it => {
    box(
      fill: t-skyll,
      inset: (x: 0.3em),
      outset: (y: 0.2em),
      radius: 0.3em,
      it
    )
  }

  // Links
  #show link: underline
  #show link: set text(fill: t-sea)

  // Typst transforms -- in markup into an en dash. Match the longest
  // operator in a single pass and keep the raw marker during measurement.
  #let arrows = (
    "<==>": [$arrow.l.r.double.long$], "<=>": [$<=>$],
    "-->": [$-->$], "–>": [$-->$], "<--": [$<--$], "<–": [$<--$],
    "==>": [$==>$], "<==": [$arrow.l.double.long$], "|->": [$|->$],
    "->": [$->$], "<-": [$<-$], "=>": [$=>$], "<=": [$arrow.l.double$],
  )
  #show regex(arrows.keys().map(key => key.replace("|", "[|]")).join("|")): it => context {
    if text.features.at("PTCG", default: 0) == 1 { it } else { arrows.at(it.text) }
  }

  // Seamless header and zebra fills, with theme-toned horizontal rules.
  #set table(
    stroke: none,
    inset: (x: 0.6em, y: 0.42em),
    align: center,
    fill: (x, y) => if y == 0 { t-sea } else if calc.even(y) { t-skyll } else { none },
  )
  #set table.hline(stroke: 0.5pt + t-sea.lighten(30%))
  #show table.cell.where(y: 0): set text(t-paper, weight: "bold")

  #doc
]

#let info(something, description) = [
  *#something* #h(1fr) *#description*\
]

// Content that wraps to its slot can be wider at its natural width.
#let _overflows-x(body, bounded, width) = {
  let natural = measure(body)
  natural.width > width + 0.01pt and calc.abs(bounded.height - natural.height) <= 0.01pt
}

// Measure each card with the width and inset the grid will actually use.
#let _card-row(component, bodies, gutter, inset, radius, fill, width: 100%) = block(
  width: width,
  breakable: false,
  layout(size => {
    // An unconstrained measure has no usable width for a fractional grid.
    if size.width == 0pt or size.width.pt() == calc.inf { return }
    let gap = gutter.to-absolute()
    let count = bodies.len()
    let cell-width = (size.width - gap * (count - 1)) / count
    if cell-width <= 0pt { panic(component + ": gutter leaves no space for the cards") }
    let card(body, height: auto) = block(
      width: cell-width,
      height: height,
      inset: inset,
      radius: radius,
      fill: fill,
      clip: true,
      align(top, body),
    )
    let height = calc.max(..bodies.map(body => measure(card(body)).height))
    grid(
      columns: (1fr,) * count,
      column-gutter: gap,
      ..bodies.enumerate().map(((index, body)) => {
        card({
          // Lay out the probe without changing the card body's flow.
          place(top + left, layout(inner => {
            let bounded = measure(body, width: inner.width)
            if _overflows-x(body, bounded, inner.width) {
              // Metadata from trial layouts is discarded by measure.
              context {
                let pos = here().position()
                [#metadata((
                  schema: "paper-typoster-card-overflow/v2",
                  component: component,
                  card_index: index + 1,
                  page: pos.page,
                  x_pt: pos.x.pt(),
                  y_pt: pos.y.pt(),
                )) <paper-typoster-card-overflow>]
              }
            }
          }))
          body
        }, height: height)
      }),
    )
  }),
)

#let textbox(inset: 0.8em, radius: 0.4em, width: 100%, gutter: 0.6em, ..bodies) = context {
  let fill = _theme-state.get().skyll
  let bodies = bodies.pos()
  if bodies.len() == 0 {
    panic("textbox requires at least one body")
  } else if bodies.len() == 1 {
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

#let takeaway(body, title: none, inset: 0.8em, radius: 0.35em) = {
  _require-content("takeaway", "body", body)
  context {
    let t = _theme-state.get()
    block(
      width: 100%,
      fill: t.skyll,
      stroke: (left: 0.22em + t.sea),
      inset: inset,
      radius: radius,
      {
        if title != none {
          block(below: 0.35em, text(font: _heading-font-state.get(), weight: 700, fill: t.sea, title))
        }
        body
      },
    )
  }
}

#let _metric-tag() = none

#let metric(value, label) = {
  _require-content("metric", "value", value)
  _require-content("metric", "label", label)
  (tag: _metric-tag, value: [#value], label: [#label])
}

#let stat-strip(gutter: 0.55em, inset: 0.7em, radius: 0.4em, ..metrics) = {
  let entries = metrics.pos()
  if entries.len() == 0 {
    panic("stat-strip requires at least one metric")
  }
  for entry in entries {
    if type(entry) != dictionary or entry.at("tag", default: none) != _metric-tag {
      panic("stat-strip entries must be created with metric(value, label)")
    }
  }

  context {
    let t = _theme-state.get()
    let font = _heading-font-state.get()
    let tiles = entries.map(entry => {
      let value(scale) = text(font: font, weight: 700, size: 1.9em * scale, fill: t.sea, entry.value)
      let label = text(font: font, size: 0.95em, entry.label)
      let natural = measure(box(value(1)))
      let label-size = measure(box(label))
      if natural.width <= 0pt or natural.height <= 0pt {
        panic("metric requires a measurable value")
      }
      if label-size.width <= 0pt or label-size.height <= 0pt {
        panic("metric requires a measurable label")
      }
      layout(size => {
        let scale = calc.clamp(size.width / natural.width, 0.6, 1.0)
        block(below: 0.28em, value(scale))
        label
      })
    })
    _card-row("stat-strip", tiles, gutter, inset, radius, t.skyll)
  }
}

#let compare-box(
  left,
  right,
  left-title: none,
  right-title: none,
  gutter: 0.55em,
  inset: 0.8em,
  radius: 0.4em,
) = {
  if left == none or right == none {
    panic("compare-box requires both left and right bodies")
  }
  context {
    let t = _theme-state.get()
    let font = _heading-font-state.get()
    let card(title, body) = {
      if title != none {
        block(below: 0.28em, text(font: font, weight: 700, fill: t.sea, title))
        block(above: 0pt, below: 0.38em, line(length: 100%, stroke: 0.5pt + t.sky))
      }
      body
    }
    _card-row(
      "compare-box",
      (card(left-title, left), card(right-title, right)),
      gutter,
      inset,
      radius,
      t.skyll,
    )
  }
}

#let poster-banner(body, accent: true, inset: 0.85em, radius: 0.4em) = context {
  let t = _theme-state.get()
  let stroke = if accent {
    (left: 0.22em + t.sea)
  } else {
    (top: 0.5pt + t.sky, bottom: 0.5pt + t.sky)
  }
  block(width: 100%, fill: t.skyll, stroke: stroke, inset: inset, radius: radius, body)
}
