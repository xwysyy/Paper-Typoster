#import "themes.typ": _resolve-theme, _theme-state
#import "elements.typ": _heading-font-state, _overflows-x, paper-typoster-elements

// Keep each paper size and its default typography together while exposing
// the two existing lookup tables to package users.
#let (paper-typoster-sizes, paper-typoster-base-sizes) = {
  let sizes = (:)
  let bases = (:)
  for (name, width, height, base) in (
    ("48x36", 48in, 36in, 26pt),
    ("60x36", 60in, 36in, 28pt),
    ("72x36", 72in, 36in, 28pt),
    ("36x48", 36in, 48in, 26pt),
    ("24x36", 24in, 36in, 22pt),
    ("a0", 841mm, 1189mm, 26pt),
    ("a0-landscape", 1189mm, 841mm, 26pt),
    ("a1", 594mm, 841mm, 22pt),
    ("a1-landscape", 841mm, 594mm, 22pt),
  ) {
    sizes.insert(name, (width: width, height: height))
    bases.insert(name, base)
  }
  (sizes, bases)
}

#let _styles = (
  clean: (title: "tinted", header: "open"),
  classic: (title: "plain", header: "bar"),
)
#let _style-state = state("paper-typoster-style", _styles.clean)
#let _page-meta-state = state("paper-typoster-page-meta", none)
#let _column-state = state("paper-typoster-column", none)
#let _epsilon = 0.01pt
#let _pt(length) = length.pt()

// Typst's contextual text.dir retains auto; mirror its language defaults.
#let _is-rtl() = if text.dir == auto {
  text.lang in ("ar", "dv", "fa", "he", "ks", "pa", "ps", "sd", "ug", "ur", "yi")
} else {
  text.dir == rtl
}

// The public left/right slots are physical. Keep the text direction inside
// each cell while compensating for the grid's RTL track order.
#let _physical-row(columns, alignments, cells) = context {
  let rtl = _is-rtl()
  grid(
    columns: if rtl { columns.rev() } else { columns },
    align: if rtl { alignments.rev() } else { alignments },
    ..if rtl { cells.rev() } else { cells },
  )
}

#let _resolve-style(field, value, fallback) = {
  if value == auto { return fallback }
  let choices = _styles.values().map(style => style.at(field))
  if value not in choices {
    panic("paper-typoster: " + field + "-style must be auto, " + choices.join(" or ") + ", got " + repr(value))
  }
  value
}

#let _title-tint(t) = color.mix((t.skyll, 60%), (t.sky, 40%), space: color.rgb)
#let _title-ink = (title: rgb("#14181f"), subtitle: luma(70), affiliations: luma(85))

#let poster-title(
  title,
  title-style: auto,
  subtitle: none,
  authors: none,
  affiliations: none,
  conference: none,
  left-logo: none,
  right-logo: none,
  logo: none,
) = layout(size => {
  let t = _theme-state.get()
  let style = _resolve-style("title", title-style, _style-state.get().title)
  let heading-font = _heading-font-state.get()
  let right-logo = if right-logo != none { right-logo } else { logo }
  let lines = (
    if conference != none {
      (text(font: heading-font, size: 1.05em, weight: "bold", fill: t.sea, conference), 0.45em)
    },
    (text(font: heading-font, size: 2.8em, weight: "extrabold", fill: _title-ink.title, title), 0.75em),
    if subtitle != none { (text(size: 1.45em, weight: "semibold", fill: _title-ink.subtitle, subtitle), 0.55em) },
    if authors != none { (text(size: 1.75em, weight: "regular", authors), 0.45em) },
    if affiliations != none { (text(size: 1.45em, fill: _title-ink.affiliations, affiliations), 0pt) },
  ).filter(line => line != none).map(((line, gap)) => {
    // Justification changes automatic hyphenation. Measure the same paragraph
    // that will be placed in the centered stack.
    let row = block(spacing: 0pt, {
      set par(justify: false, leading: 0.35em)
      line
    })
    (row, gap)
  })
  // Drop only the trailing gap after the last present line.
  let title-block = align(center, stack(..lines.flatten().slice(0, -1)))

  let logos = (left-logo, right-logo).filter(item => item != none)
  let logo-gutter = 1.4em.to-absolute()
  let logo-width = logos.map(item => measure(item).width).sum(default: 0pt)
  let title-width = size.width - logo-width - logo-gutter * logos.len()
  // Typst caps a ragged paragraph's measured width at the constraint.
  // Probe just past the slot to distinguish exact fits from an overlong
  // word, even when the rest of the paragraph wraps to another line.
  let limit = title-width + _epsilon
  let overflow = title-width <= 0pt or lines.any(((line, _)) =>
    measure(line).width > limit and measure(line, width: limit).width >= limit
  )
  let content = if logos.len() == 0 {
    title-block
  } else {
    _physical-row(
      (auto, 1fr, auto),
      (left + horizon, center + top, right + horizon),
      (
        left-logo,
        pad(
          left: if left-logo == none { 0pt } else { logo-gutter },
          right: if right-logo == none { 0pt } else { logo-gutter },
          title-block,
        ),
        right-logo,
      ),
    )
  }

  let band = block.with(width: 100%, spacing: 0pt, breakable: false,
    inset: (top: 0.5em, bottom: 1.2em))
  let height = measure(band(content), width: size.width).height
  block(width: 100%, spacing: 0pt, breakable: false, {
    context {
      let pos = here().position()
      let page-height = page.height
      // Paint beyond the measured box, leaving half the bottom inset clear.
      let gap = 0.6em.to-absolute()
      let tinted = style == "tinted"
      [#metadata((
        schema: "paper-typoster-title/v2",
        title_style: style,
        tint_bottom_pt: if tinted { _pt(pos.y + height - gap) },
        page: pos.page,
        x_pt: _pt(pos.x),
        y_pt: _pt(pos.y),
        width_pt: _pt(size.width),
        height_pt: _pt(height),
        page_height_pt: if page-height == auto { none } else { _pt(page-height) },
        height_ratio: if page-height == auto { none } else { height / page-height },
        overflow_x: overflow,
      )) <paper-typoster-title>]
      if tinted {
        band(
          fill: gradient.linear(_title-tint(t), t.skyll, angle: 90deg, space: color.rgb),
          outset: (top: pos.y, left: pos.x, right: page.width - pos.x - size.width, bottom: -gap),
          content,
        )
      } else {
        band(content)
      }
    }
  })
})

#let _section-title-text(title) = {
  if type(title) != content { return str(title) }
  if title.has("text") { return title.text }
  if title.has("children") { return title.children.map(_section-title-text).join() }
  if title.has("body") { return _section-title-text(title.body) }
  if title == [ ] or title.func() == linebreak { return " " }
  repr(title)
}

#let poster-section(title, body, header-style: auto) = {
  if body == none or body == [] { panic("poster-section: body must not be empty") }

  layout(size => {
    let t = _theme-state.get()
    let heading-font = _heading-font-state.get()
    let style = _resolve-style("header", header-style, _style-state.get().header)
    let header = {
      set par(justify: false, leading: 0.35em)
      let heading = text.with(font: heading-font, weight: "bold", size: 1.7em)
      if style == "bar" {
        block(
          width: 100%,
          spacing: 0pt,
          fill: t.sea,
          inset: (x: 1em, y: 0.48em),
          align(center, heading(fill: t.paper, title)),
        )
      } else {
        // The default bottom edge is the baseline, which hides descender
        // height from layout. Measure the heading's ink before adding the gap.
        stack(
          block(width: 100%, spacing: 0pt, heading(fill: t.sea, bottom-edge: "bounds", title)),
          0.32em,
          rect(
            width: 100%,
            height: 0.12em,
            radius: (left: 0.06em),
            stroke: none,
            fill: gradient.linear(
              (t.sea, 0%),
              (t.sky, 42%),
              (t.sky.transparentize(100%), 92%),
              (t.sky.transparentize(100%), 100%),
            ),
          ),
        )
      }
    }
    let body-size = measure(body, width: size.width)
    if body-size.height < _epsilon {
      panic("poster-section: body must have measurable height")
    }
    let inner = block(width: 100%, spacing: 0pt, breakable: false, {
      header
      v(0.5em)
      body
    })
    let height = measure(inner, width: size.width).height
    let overflow = _overflows-x(body, body-size, size.width)
    block(width: 100%, spacing: 0pt, breakable: false, {
      context {
        let pos = here().position()
        [#metadata((
          schema: "paper-typoster-section/v2",
          title: _section-title-text(title),
          page: pos.page,
          column: _column-state.get(),
          header_style: style,
          x_pt: _pt(pos.x),
          y_pt: _pt(pos.y),
          width_pt: _pt(size.width),
          height_pt: _pt(height),
          body_y_pt: _pt(pos.y + height - body-size.height),
          body_height_pt: _pt(body-size.height),
          overflow_x: overflow,
          empty: false,
        )) <paper-typoster-section>]
      }
      inner
    })
  })
}

// Preserve reading order while balancing the heights measured at each column's width.
#let _partition(heights, section-gap, available-height, balance) = {
  let column-count = heights.len()
  let section-count = heights.first().len()
  if section-count <= column-count {
    return range(section-count) + (section-count,) * (column-count - section-count + 1)
  }
  if column-count == 1 { return (0, section-count) }

  let prefixes = heights.map(column => {
    let prefix = (0pt,)
    for height in column { prefix.push(prefix.last() + height) }
    prefix
  })

  // Splitting by section count gives a feasible upper bound for min-max.
  // Min-range must also keep every split that fits, even if taller.
  let limit = if balance == "min-range" { available-height } else { 0pt }
  for (i, prefix) in prefixes.enumerate() {
    let start = calc.floor(section-count * i / column-count)
    let end = calc.floor(section-count * (i + 1) / column-count)
    limit = calc.max(limit, prefix.at(end) - prefix.at(start) + (end - start - 1) * section-gap)
  }

  // A smaller attainable interval dominates one containing it. Adding the
  // same next column preserves containment and cannot reverse that ordering.
  let previous = (((low: none, high: 0pt, splits: (0,)),),) + ((),) * section-count
  for (index, prefix) in prefixes.enumerate() {
    let current = ((),) * (section-count + 1)
    let last-end = section-count - (column-count - index - 1)
    let first-end = if index == column-count - 1 { last-end } else { index + 1 }
    let first-start = index
    let height-between(start, end) = prefix.at(end) - prefix.at(start) + (end - start - 1) * section-gap
    for end in range(first-end, last-end + 1) {
      // Nonnegative heights and gaps let us retire an overlong start
      // permanently. The first column can only start at section zero.
      while first-start < end and height-between(first-start, end) > limit { first-start += 1 }
      if index == 0 and first-start > 0 { break }
      let choices = ()
      for start in range(first-start, if index == 0 { 1 } else { end }) {
        let height = height-between(start, end)
        for prior in previous.at(start) {
          let low = if prior.low == none { height } else { calc.min(prior.low, height) }
          let high = calc.max(prior.high, height)
          if not choices.any(other => other.low >= low and other.high <= high) {
            choices = choices.filter(other => other.low > low or other.high < high)
            choices.push((low: low, high: high, splits: prior.splits + (end,)))
          }
        }
      }
      current.at(end) = choices
    }
    previous = current
  }

  let choices = previous.last()
  if balance == "min-range" {
    let fitting = choices.filter(choice => choice.high <= available-height)
    if fitting.len() > 0 {
      return fitting.sorted(key: c => (c.high - c.low, c.high)).first().splits
    }
  }
  choices.sorted(key: c => (c.high, c.high - c.low)).first().splits
}

#let poster-grid(
  columns: 3,
  gutter: 0.55in,
  section-gap: 0.55em,
  top: none,
  bottom: none,
  balance: "min-max",
  id: "main",
  ..sections-args,
) = {
  let tracks = if type(columns) == int and columns >= 1 {
    (1fr,) * columns
  } else if (
    type(columns) == array and columns.len() > 0
    and columns.all(weight => type(weight) == fraction and weight > 0fr)
  ) {
    columns
  } else {
    panic("poster-grid: columns must be a positive integer or a non-empty array of positive fr lengths")
  }
  if balance not in ("min-max", "min-range") {
    panic("poster-grid: balance must be `min-max` or `min-range`, got " + repr(balance))
  }
  if type(id) != str { panic("poster-grid: id must be a string") }
  let sections = sections-args.pos()
  let column-count = tracks.len()
  let section-count = sections.len()

  layout(size => {
    let gutter = gutter.to-absolute()
    let gap = section-gap.to-absolute()
    if gutter < 0pt or gap < 0pt {
      panic("poster-grid: gutter and section-gap must be nonnegative")
    }
    let track-width = size.width - (column-count - 1) * gutter
    if track-width <= 0pt { panic("poster-grid: gutter leaves no space for the columns") }
    let total-weight = tracks.sum()
    let widths = tracks.map(weight => track-width * (weight / total-weight))

    let bands = (top, bottom).map(body => if body != none {
      block(width: 100%, spacing: 0pt, breakable: false, body)
    })
    let (top-band, bottom-band) = bands
    let (top-height, bottom-height) = bands.map(band =>
      if band == none { 0pt } else { measure(band, width: size.width).height })
    let band-gaps = bands.filter(band => band != none).len() * gap
    let top-label = label("paper-typoster-top-band:" + id)
    let bottom-label = label("paper-typoster-bottom-band:" + id)

    // A page layout reports the full body region even after preceding content.
    let page-meta = _page-meta-state.get()
    let page-height = if page-meta == none { size.height } else { page-meta.height }
    let container-height = if page-meta == none { size.height } else {
      calc.max(0pt, calc.min(size.height, page-height - page-meta.bottom - here().position().y))
    }
    let available = calc.max(0pt, container-height - top-height - bottom-height - band-gaps)
    let distinct-widths = widths.dedup()
    let heights-by-width = distinct-widths.map(width =>
      sections.map(section => measure(section, width: width).height)
    )
    let heights = widths.map(width => heights-by-width.at(distinct-widths.position(w => w == width)))
    let splits = _partition(heights, gap, available, balance)
    let selected-heights = ()
    let column-bodies = ()
    let column-facts = ()
    let x-offset = 0pt
    for (index, width) in widths.enumerate() {
      let start = splits.at(index)
      let end = splits.at(index + 1)
      let chosen = heights.at(index).slice(start, end)
      let natural = chosen.sum(default: 0pt) + calc.max(0, end - start - 1) * gap
      let col = stack(spacing: gap, ..sections.slice(start, end))
      let rendered = measure(col, width: width).height
      selected-heights += chosen
      column-bodies.push({
        _column-state.update(index + 1)
        col
      })
      column-facts.push((
        index: index + 1,
        start: start,
        end: end,
        section_count: end - start,
        x_offset: x-offset,
        width: width,
        natural: natural,
        rendered: rendered,
      ))
      x-offset += width + gutter
    }

    let max-natural = calc.max(..column-facts.map(col => col.natural))
    let max-rendered = calc.max(..column-facts.map(col => col.rendered))
    let min-rendered = calc.min(..column-facts.map(col => col.rendered))
    let overflow = calc.max(0pt, top-height + bottom-height + band-gaps + max-rendered - container-height)
    let compressed = column-facts.any(col => col.rendered + _epsilon < col.natural)
    let ratio-height = if available > 0pt { available } else { page-height }
    let surrounding-column = _column-state.get()
    let right-to-left = _is-rtl()

    // Keep the layout's anchor on its starting page if the grid must move.
    block(height: 0pt, spacing: 0pt, [])
    if top != none {
      [#top-band#top-label]
      v(gap)
    }
    block(width: 100%, spacing: 0pt, breakable: false, {
      context {
        let pos = here().position()
        let top-pos = if top != none {
          let band = query(selector(top-label).before(here())).last(default: none)
          if band != none { band.location().position() }
        }
        let bottom-pos = if bottom != none {
          let band = query(selector(bottom-label).after(here())).first(default: none)
          if band != none { band.location().position() }
        }
        [#metadata((
          schema: "paper-typoster-layout/v2",
          id: id,
          page: pos.page,
          column_count: column-count,
          section_count: section-count,
          balance: balance,
          col_widths_pt: widths.map(_pt),
          gutter_pt: _pt(gutter),
          section_gap_pt: _pt(gap),
          base_size_pt: _pt(text.size),
          grid_origin_pt: (x: _pt(pos.x), y: _pt(pos.y)),
          top_band_height_pt: _pt(top-height),
          top_band_y_pt: if top-pos != none { _pt(top-pos.y) },
          top_band_page: if top-pos != none { top-pos.page },
          bottom_band_height_pt: _pt(bottom-height),
          bottom_band_y_pt: if bottom-pos != none { _pt(bottom-pos.y) },
          bottom_band_page: if bottom-pos != none { bottom-pos.page },
          layout_container_height_pt: _pt(container-height),
          available_height_pt: _pt(available),
          splits: splits,
          section_heights_pt: selected-heights.map(_pt),
          section_heights_by_column_pt: heights.map(column => column.map(_pt)),
          columns: column-facts.map(col => (
            index: col.index,
            start: col.start,
            end: col.end,
            section_count: col.section_count,
            x_pt: _pt(pos.x + if right-to-left {
              size.width - col.x_offset - col.width
            } else {
              col.x_offset
            }),
            y_pt: _pt(pos.y),
            width_pt: _pt(col.width),
            natural_height_pt: _pt(col.natural),
            rendered_height_pt: _pt(col.rendered),
            shortfall_vs_max_pt: _pt(max-natural - col.natural),
            fill_ratio: col.rendered / ratio-height,
            overflow_pt: _pt(calc.max(0pt, col.rendered - available)),
          )),
          fit: (
            state: if overflow > _epsilon { "overflow" } else if compressed { "compressed" } else { "normal" },
            max_fill_ratio: max-rendered / ratio-height,
            min_fill_ratio: min-rendered / ratio-height,
            range_ratio: (max-rendered - min-rendered) / ratio-height,
            page_overflow_ratio: overflow / page-height,
          ),
        )) <paper-typoster-layout>]
      }
      grid(columns: widths, column-gutter: gutter, align: std.top + left, ..column-bodies)
      _column-state.update(surrounding-column)
    })
    if bottom != none {
      v(gap)
      [#bottom-band#bottom-label]
    }
  })
}

#let paper-typoster(
  doc,
  title: none,
  subtitle: none,
  authors: none,
  affiliations: none,
  conference: none,
  left-logo: none,
  right-logo: none,
  logo: none,
  footer-left: none,
  footer-center: none,
  footer-right: none,
  footer: none,
  theme: "sky",
  style: "clean",
  title-style: auto,
  header-style: auto,
  size: "48x36",
  paper: auto,
  margin: auto,
  font: ("Times New Roman", "Liberation Serif", "Libertinus Serif", "Noto Serif CJK SC"),
  heading-font: ("Libertinus Sans", "Noto Sans CJK SC"),
  code-font: ("Maple Mono", "Noto Sans Mono CJK SC"),
  base-size: auto,
  lang: "en",
) = {
  let t = _resolve-theme(theme)
  if style not in _styles {
    panic("paper-typoster: style must be `clean` or `classic`, got " + repr(style))
  }
  let preset = _styles.at(style)
  let title-style = _resolve-style("title", title-style, preset.title)
  let header-style = _resolve-style("header", header-style, preset.header)
  if size not in paper-typoster-sizes {
    panic("paper-typoster: unknown size " + repr(size)
      + "; available sizes: " + paper-typoster-sizes.keys().join(", "))
  }
  let page-size = if paper == auto { paper-typoster-sizes.at(size) } else { paper }
  let default-base-size = paper-typoster-base-sizes.at(size)
  let default-margin = (x: 0.72in, y: 0.55in)
  let has-footer = (footer, footer-left, footer-center, footer-right).any(item => item != none)
  let poster-footer = if has-footer {
    align(bottom, _physical-row(
      (1fr, 1fr, 1fr),
      (left, center, right),
      (if footer-left != none { footer-left } else { footer }, footer-center, footer-right)
        .map(item => text(size: 0.46em, fill: luma(85), item)),
    ))
  }

  set text(
    font: font,
    lang: lang,
    size: if base-size == auto { default-base-size } else { base-size },
    weight: "regular",
    style: "normal",
  )
  set page(
    width: page-size.width,
    height: page-size.height,
    margin: if margin == auto { default-margin } else { margin },
    fill: t.page-fill,
    numbering: none,
    footer: poster-footer,
  )
  set par(justify: true, leading: 0.58em)
  set heading(numbering: none)
  show: paper-typoster-elements.with(t-sea: t.sea, t-sky: t.sky, t-skyll: t.skyll, t-paper: t.paper, code-font: code-font)

  _theme-state.update(t)
  _style-state.update((title: title-style, header: header-style))
  _heading-font-state.update(heading-font)
  // Measure the actual page region to include relative, asymmetric and auto margins.
  block(spacing: 0pt, align(start, layout(region => {
    let pos = here().position()
    let top = pos.y
    let left = if _is-rtl() { pos.x - region.width } else { pos.x }
    let right = page-size.width - region.width - left
    let bottom = page-size.height - region.height - top
    // Subtraction can leave round-off at an exactly zero margin.
    let margin-pt(value) = calc.round(_pt(value), digits: 9)
    let smaller-margin = (
      calc.min(left, right) < default-margin.x - _epsilon
      or calc.min(top, bottom) < default-margin.y - _epsilon
    )
    _page-meta-state.update((height: page-size.height, bottom: bottom))
    [#metadata((
      schema: "paper-typoster-page/v2",
      page: pos.page,
      page_width_pt: _pt(page-size.width),
      page_height_pt: _pt(page-size.height),
      margin_pt: (left: margin-pt(left), right: margin-pt(right), top: margin-pt(top), bottom: margin-pt(bottom)),
      base_size_pt: _pt(text.size),
      default_base_size_pt: _pt(default-base-size),
      style: style,
      title_style: title-style,
      header_style: header-style,
      page_fill_hex: t.page-fill.to-hex(),
      skyll_hex: t.skyll.to-hex(),
      has_footer: has-footer,
      theme_name: if type(theme) == str { theme } else { "custom" },
      style_overridden: (base-size != auto and text.size < default-base-size)
        or (margin != auto and smaller-margin),
    )) <paper-typoster-page>]
  })))

  if title != none {
    poster-title(
      title,
      subtitle: subtitle,
      authors: authors,
      affiliations: affiliations,
      conference: conference,
      left-logo: left-logo,
      right-logo: right-logo,
      logo: logo,
    )
  }
  doc
}
