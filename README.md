# Paper-Typoster

English · [简体中文](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/README-zh.md)

Paper-Typoster makes academic posters in Typst. It measures each section at the width of its candidate column, then chooses column breaks that keep the sections in reading order. The poster exports page, title, grid, and section measurements for layout checks.

Requires Typst 0.15.0. The package has no Typst package dependencies.

## Preview

![Sky starter with a tinted title and open section headings](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/thumbnail.png)

The three-column `a1-landscape` starter in `template/main.typ` pairs the `sky` palette with the default `clean` style. Full 48 × 36 in conference examples live in [examples](https://github.com/xwysyy/Paper-Typoster/tree/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/examples).

## Quick start

Initialize and compile the three-column starter.

```bash
typst init @preview/paper-typoster:0.2.0 my-poster
cd my-poster
typst compile main.typ
```

For an existing project, import the package and put sections into the grid in reading order. This example and the starter run with Typst's embedded fonts.

```typst
#import "@preview/paper-typoster:0.2.0": *

#show: paper-typoster.with(
  title: [Measuring Soil Moisture After Rain],
  subtitle: [An illustrative field study],
  authors: [Ada Researcher · Ben Example],
  size: "a1-landscape",
  theme: "forest",
  style: "clean",
  font: "Libertinus Serif",
  heading-font: "Libertinus Serif",
  code-font: "DejaVu Sans Mono",
)

#poster-grid(
  columns: 3,
  poster-section[Question][How quickly does soil moisture drop after a storm?],
  poster-section[Method][Record hourly readings at two depths for one week.],
  poster-section[Finding][
    #takeaway[The surface layer dried sooner than the deeper layer.]
  ],
)
```

## Components

| API | Use |
| --- | --- |
| `paper-typoster` | Set paper size, palette, style, typography, title, and footer. |
| `poster-title` | Set a title band with optional subtitle, conference, authors, affiliations, and left and right logos. |
| `poster-section` | Write a titled section using `poster-section[Title][Body]`. Set `header-style` on a section to override the poster setting. |
| `poster-grid` | Balance a flat list of sections. `columns: 3` gives equal widths, and `columns: (1fr, 1.35fr, 1fr)` assigns more room to the middle column. `top` and `bottom` span the grid. |
| `textbox` | Highlight a block or render several blocks as equal-height cards. |
| `takeaway` | Highlight a finding with an accent border and an optional title. |
| `stat-strip`, `metric` | Show headline numbers with labels. |
| `compare-box` | Place two comparable items side by side. |
| `poster-banner` | Add a full-width research question or references strip. |
| `info`, `red`, `bred`, `yellow`, `byellow` | Set a label with a value or highlight a short span of text. |

The default `48x36` preset is 48 × 36 inches. Additional US sizes are `60x36`, `72x36`, `36x48`, and `24x36`. ISO sizes are `a0`, `a0-landscape`, `a1`, and `a1-landscape`. Set `paper` for custom dimensions and `font`, `heading-font`, or `code-font` to select fonts available in your environment. [Preset dimensions and font defaults](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/CUSTOMIZATION.md)

## Themes and styles

Choose a palette with `theme` and a layout style with `style`. Both styles work with `"sky"`, `"sunset"`, `"forest"`, `"midnight"`, `"violet"`, `"graphite"`, and custom palettes. These two posters use the same `sunset` palette.

| `style: "clean"` (default) | `style: "classic"` |
| --- | --- |
| ![Sunset with a tinted title and open headings](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/tests/visual-baseline/theme-sunset-clean.png) | ![Sunset with a plain title and solid section bars](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/tests/visual-baseline/theme-sunset-classic.png) |
| `title-style: "tinted"` extends a pale gradient to the top and side edges. | `title-style: "plain"` keeps the page background behind the title. |
| `header-style: "open"` puts a fading rule below each heading. | `header-style: "bar"` sets light text on a solid bar. |

Both options default to `auto` and inherit independently from `style`. For a tinted title with solid section bars, set just `header-style: "bar"`. To keep the previous plain title and solid bars, set `style: "classic"`. You can also set `title-style` on a standalone `poster-title`.

A custom theme is a dictionary of five required colors.

| Field | Where it appears |
| --- | --- |
| `sea` | Solid headers, open header text, links, table headers, and accents |
| `sky` | Title gradient, heading rule, and light dividers |
| `skyll` | Title gradient, card and code fills, and alternating table rows |
| `paper` | Text on solid headers and table headers |
| `page-fill` | Page background |

## Guides

- [Authoring posters and checking layout](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/AUTHORING.md)
- [Visual design, column balancing, and telemetry](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/DESIGN.md)
- [Customization and release staging](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/CUSTOMIZATION.md)
- [Custom theme prompt](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/THEME-GENERATOR.md)
- [Tests and visual regression](https://github.com/xwysyy/Paper-Typoster/blob/6c45cf9542585fdb4909ee69f0adfb50f466d9ba/docs/TESTING.md)

The palette and typography follow the conventions of [xwysyy-typst 0.5.0](https://github.com/xwysyy/xwysyy-typst/tree/v0.5.0).

## License

[MIT](./LICENSE)
