# Authoring Posters With Paper-Typoster

This note is for generating a poster from a paper or project using the public Paper-Typoster template.

## Style

- Use the template API: `paper-typoster`, `poster-title`, `poster-section`, `poster-grid`, `textbox`, and the optional color emphasis helpers.
- Keep typography, margins, section bars, and the column-balancing behavior stable.
- Prefer `*bold*` for visible emphasis at poster scale.
- Avoid ad hoc poster widgets such as statistic cards, callout boxes, chips, and custom flow-node styles unless the repository explicitly adds them as public components.

## Content

- Keep claims at the same strength as the source paper. If the paper says a result suggests a trend, do not rewrite it as proof.
- Use paper figures directly with `#image()` when the source figure is available as PDF, PNG, or SVG.
- For paper tables, prefer rendering the paper's LaTeX table to a cropped PDF, then embed it with `#image()` and `kind: table`.
- Keep source notes in the poster project if needed. Do not commit private source maps to this public template repository.

## Layout

- Use one page unless the target venue asks otherwise.
- Pass sections flat and in reading order to `poster-grid`; the grid chooses column breaks.
- When the poster is too full or unbalanced, edit content by moving, trimming, merging, or adding sections.
- Do not solve layout pressure by shrinking figures, reducing global font size, changing margins, or adding vertical justification.

## Minimal Skeleton

```typst
#import "paper-typoster.typ": *

#show: paper-typoster.with(
  title: [#text(fill: sea)[Benchmark]: A One-Line Subtitle],
  authors: [Author A, Author B],
  affiliations: [Example University],
  left-logo: image("logo.pdf", height: 4in),
  theme: "sky",
  size: "48x36",
  base-size: 26pt,
)

#poster-grid(
  columns: 3,
  poster-section[Motivation][...],
  poster-section[Method][...],
  poster-section[Results][...],
  poster-section[Conclusion][...],
)
```

## Checks

```bash
typst compile --root . <poster>.typ
typst query --root . <poster>.typ '<paper-typoster-layout>' \
  --field value --one --format json > /tmp/paper-typoster-layout.json
python tools/poster-check.py /tmp/paper-typoster-layout.json --rules tools/poster-rules.toml
```

The public synthetic examples live at `examples/poster.typ` and `examples/poster-sunset.typ`.
