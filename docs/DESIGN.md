# Paper-Typoster Design Notes

Paper-Typoster is a local Typst poster template adapted from the `xwysyy/xwysyy-typst` poster theme. The design goal is a stable academic poster surface: predictable typography, fixed section styling, and automatic column grouping for sections written in reading order.

## Visual Parameters

All text sizes scale from `base-size`, which defaults to `26pt` in the public example.

Title band:

- Three-column layout: left logo, centered text block, right logo
- Title size: `3.0em`
- Author size: `2.0em`
- Affiliation size: `1.7em`
- Logo/title gutter: `1.4em`
- Title-band bottom gap: `0.85em`

Section header:

- Header height: `2.5em`
- Header text size: `1.85em`
- Header text weight: bold
- `sky` uses a deep blue bar with light text
- `sunset` uses a warm light bar with dark red text

Body:

- Default font: Times New Roman and Noto Serif CJK SC
- Paragraph leading: `0.58em`
- List spacing: `1.6em`
- `textbox` fill follows the active theme
- Strong text uses stroke-based weight increase without changing font size

## Layout Mechanism

`poster-grid` takes sections as a flat list:

```typst
#poster-grid(
  poster-section[Intro][...],
  poster-section[Method][...],
  poster-section[Results][...],
)
```

The grid measures every section at the final column width, then solves an order-preserving K-partition problem. The objective is to minimize the tallest natural column height. Sections keep reading order and are never split across columns.

The grid exports layout metadata with the label `<paper-typoster-layout>` and schema `paper-typoster-layout/v1`. The checker uses that metadata to report:

- DP min-max objective
- visual balance
- rendered-flow compression
- possible adjacent section moves

Example:

```bash
typst query --root . examples/poster.typ '<paper-typoster-layout>' \
  --field value --one --format json > /tmp/paper-typoster-layout.json
python tools/poster-check.py /tmp/paper-typoster-layout.json --rules tools/poster-rules.toml
```

## Figure And Table Workflow

Use normal Typst figures for images:

```typst
#figure(image("figures/teaser.pdf", width: 100%), caption: [Teaser.])
```

Paper tables can be embedded as rendered images. Add `kind: table` so the caption uses the table counter:

```typst
#figure(
  image("figures/main-table.pdf", width: 100%),
  kind: table,
  caption: [Main results.],
)
```

`tools/wrap_table_standalone.tex` can help render a LaTeX table into a standalone cropped PDF.

## Stable Rules

- Keep layout and style parameters stable within a poster.
- Fix crowded or unbalanced layouts by editing content.
- Do not add vertical justification to force equal column bottoms.
- Do not shrink global font size, figures, or margins to hide layout pressure.
- Keep examples synthetic unless the assets are explicitly licensed for public release.
