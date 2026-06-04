<h1 align="center">Paper-Typoster</h1>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://typst.app"><img src="https://img.shields.io/badge/Typst-%E2%89%A5%200.14-239dad.svg" alt="Typst version: >= 0.14"></a>
  <a href="https://github.com/touying-typ/touying"><img src="https://img.shields.io/badge/touying-0.7.3-blueviolet.svg" alt="touying 0.7.3"></a>
</p>

Academic conference poster template for [Typst](https://typst.app) with measurement-driven layout: it measures every section at compile time and solves an order-preserving partition DP for optimally balanced columns. Every compile also exports each column's exact leftover whitespace as a structured signal, so an agent can coordinate the layout from precise gap numbers.

## Features

- Poster entry with size presets: 48 x 36, 60 x 36, 72 x 36, and 24 x 36 in
- `poster-grid` takes flat sections and splits them into columns with an order-preserving DP
- Blue section-header bars, `textbox` blocks, `*bold*` emphasis, Times + Noto Serif CJK typography
- `sky` and `sunset` themes
- Automatic Figure and Table numbering; paper-table screenshots tagged `kind: table` get a separate counter
- Optional layout checker that reads exported layout metadata and flags imbalance or squeezed text

## Preview

![Paper-Typoster sky poster](assets/preview.png)

Sky source: [`examples/poster.typ`](examples/poster.typ)

```bash
typst compile --root . examples/poster.typ
```

![Paper-Typoster sunset poster](assets/preview-sunset.png)

Sunset source: [`examples/poster-sunset.typ`](examples/poster-sunset.typ)

```bash
typst compile --root . examples/poster-sunset.typ
```

The example figures and tables are pre-rendered PDFs in `examples/figures/`, embedded with `kind: table` for tables. SVG logos also live in `examples/figures/`.

## Quick Start

Copy `paper-typoster.typ` and the `src/` directory into your poster project, then import by relative path:

```typst
#import "paper-typoster.typ": *

#show: paper-typoster.with(
  title: [#text(fill: sea)[MyBench]: A One-line Subtitle],
  authors: [First Author, Second Author, Third Author],
  affiliations: [Your University],
  left-logo: image("logo.pdf", height: 4in),
  theme: "sky",
  size: "48x36",
  base-size: 26pt,
)

#poster-grid(
  columns: 3,

  poster-section[Motivation][
    Body text with *bold* emphasis.
    #figure(image("figures/teaser.pdf", width: 100%), caption: [Teaser.])
  ],

  poster-section[Method][
    - *Step one.* What it does.
    - *Step two.* What it does.
  ],

  poster-section[Results][
    #figure(
      image("figures/main_table.pdf", width: 100%),
      kind: table,
      caption: [Main results.],
    )
  ],
)
```

Compile from the project root with `--root .` so relative imports and figure paths resolve.

## Component Reference

| API | Usage |
|-----|-------|
| `paper-typoster` | `#show: paper-typoster.with(title: ..., size: "48x36", theme: "sky")` poster entry |
| `poster-title` | Title band with optional logos, title, authors, and affiliations |
| `poster-section` | `#poster-section[Header][body]` section header bar and body |
| `poster-grid` | `#poster-grid(columns: 3, <section>, <section>, ...)` flat sections, DP auto-split |
| `textbox` | `#textbox[...]` single box or `#textbox([A], [B])` equal-height columns |
| `red` / `bred` / `yellow` / `byellow` | Optional inline color emphasis; prefer `*bold*` for high contrast at poster scale |

Figures and paper-table screenshots both use `#figure(image(...))`. Add `kind: table` to a paper table so it gets a `Table N` caption on its own counter.

## Sizes And Themes

| `size:` | Dimensions |
|---------|------------|
| `"48x36"` | 48 x 36 in |
| `"60x36"` | 60 x 36 in |
| `"72x36"` | 72 x 36 in |
| `"24x36"` | 24 x 36 in |

`theme:` is `"sky"` or `"sunset"`. Section bars, accents, and `textbox` fills follow the active theme.

## Layout Checker

`poster-grid` exports per-column layout facts as labeled metadata. The checker reports the DP objective, visual balance, and flow-compression signals:

```bash
typst query --root . examples/poster.typ '<paper-typoster-layout>' \
  --field value --one --format json > layout.json
python tools/poster-check.py layout.json --rules tools/poster-rules.toml
```

When a column is short or a poster overflows, adjust content: move, trim, merge, or add sections. Keep the template style stable.

## Requirements

- Typst >= 0.14
- touying 0.7.3 and physica 0.9.8, downloaded by Typst on first compile
- Fonts: Times New Roman and Noto Serif CJK SC, or pass a replacement through `font:`

## License

[MIT](./LICENSE). Adapted from the [xwysyy/xwysyy-typst](https://github.com/xwysyy/xwysyy-typst) poster theme and built on [touying](https://github.com/touying-typ/touying).
