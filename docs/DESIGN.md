# Visual design and layout telemetry

Paper-Typoster measures content at compile time to select column breaks. The same section and component layouts are used for measurement and placement, so a change in font, figure size, or wrap point changes the balancing input.

## Visual grammar

The five theme fields are `sea` (primary ink and dark paint), `sky` (accent), `skyll` (light component fill), `paper` (ink on dark paint), and `page-fill` (page background). Section headings use `paper` on `sea` or `sea` on `page-fill`. Both pairs must meet 4.5:1 contrast.

The `style` preset selects a title treatment and section headings independently of the palette. The default `clean` preset selects `tinted` and `open`. The `classic` preset selects `plain` and `bar`. An explicit `title-style` or `header-style` replaces only that part of the preset. With `auto`, a standalone `poster-title` or `poster-section` inherits the corresponding page setting.

The title band has a centered text stack with optional logos to either side. Left and right logo and footer slots refer to the physical page edges in both text directions. Each title line has its own spacing. The conference uses bold `heading-font` at `1.05em`, the title uses extra-bold `heading-font` at `2.8em`, the subtitle uses semibold at `1.45em`, the authors use regular at `1.75em`, and the affiliations use `1.45em`. The subtitle and affiliations have subdued grayscale ink.

A `plain` title leaves the page fill visible. A `tinted` title blends 60% `skyll` with 40% `sky` in RGB at the top edge, then fades vertically to `skyll`. The conference (`sea`), title (`#14181f`), subtitle (`#464646`), and affiliations (`#555555`) must each reach 4.5:1 against the darkest stop. The background extends from the title's physical position to the top, left, and right page edges. It ends `0.6em` above the bottom of the measured band. This paint leaves the logo slots, text width, and grid origin unchanged. The overflow check measures the same paragraphs used for placement, including their hyphenation settings.

Section titles are bold in `heading-font`. The `bar` style uses a full-width `sea` background and `paper` text. The `open` style uses `sea` text and a full-width `0.12em` rule, with a `0.32em` gap below the heading's ink bounds. The rule starts at `sea`, passes through `sky` at 42%, and is transparent from 92% through the right edge. Set the global style on `paper-typoster` or override it on an individual `poster-section`.

Body text uses `0.58em` paragraph leading, and lists and enumerations use `1.2em` spacing. Strong text increases size to `1.1em` with font weight, tracking, and hair spacing. Table captions sit above the table. Figure captions sit below. Cards, code blocks, and zebra table rows use `skyll`. Inline code uses paint outset to keep the text on the surrounding baseline. Arrow substitutions apply to prose and leave raw code literal. Use `-->` for a long right arrow and `\<--` for a long left arrow in markup, where a bare `<--` starts a label.

## Column partition

Pass a flat sequence of sections to `poster-grid`. A column count assigns equal widths. An array of positive fractional lengths lets the same grid assign different widths. After reserving gutters, the grid apportions the remaining width by those fractions and measures all sections at each distinct column width.

A segment consists of consecutive sections, and its natural height is the sum of their measured heights plus the gaps between them. Dynamic programming tracks attainable height ranges for consecutive partitions. It discards a partial range when another range from the same prefix lies inside it, since appending an identical segment preserves that relation. Sections keep their original order and stay together. Spare columns follow the occupied ones when there are fewer sections than columns.

- `min-max` minimizes the tallest natural column height, then minimizes the difference between the tallest and shortest.
- `min-range` minimizes that difference among partitions that fit, then prefers a lower maximum height. If no candidate fits, it uses the `min-max` split and the telemetry carries the overflow.

Both `gutter` and `section-gap` must be nonnegative. An initial split by section count bounds the tallest column needed for `min-max`. For `min-range`, the search also retains all splits within the available height. Once a segment exceeds this limit, adding more sections cannot make it fit.

The writing area available to the columns is the remaining body region after the title and any preceding content, with the spanning bands and their gaps subtracted. The top and bottom bands participate in the budget and have their own physical locations. Layout overflow can force content onto a later page. The grid reports the remaining budget at its starting location as well as the physical location of the rendered columns.

## v2 telemetry

The checker queries the labels below. A measurement pass does not insert records into the query stream. Coordinates are physical points from the top-left of the relevant physical page (`x` grows rightward, `y` downward). Page numbers and column indices start at 1. Section indices in splits and column ranges start at 0. An `end` index is exclusive.

| Label | Schema | Record |
| --- | --- | --- |
| `<paper-typoster-page>` | `paper-typoster-page/v2` | `page`, `page_width_pt`, `page_height_pt`, four-sided `margin_pt`, `base_size_pt`, `default_base_size_pt`, `style`, `title_style`, `header_style`, `page_fill_hex`, `skyll_hex`, `theme_name`, `has_footer`, and `style_overridden`. `style` names the preset. `title_style` and `header_style` give its resolved page settings. Only an explicit base size or margin below the size preset sets `style_overridden`. |
| `<paper-typoster-title>` | `paper-typoster-title/v2` | `page`, `title_style`, `tint_bottom_pt`, `x_pt`, `y_pt`, `width_pt`, `height_pt`, `page_height_pt`, `height_ratio`, and `overflow_x`. `title_style` includes local overrides. `tint_bottom_pt` is the physical y-coordinate of the gradient's bottom edge, or `null` for `plain`. The measured box and height ratio exclude the bleed. A poster without a title has no title record. |
| `<paper-typoster-layout>` | `paper-typoster-layout/v2` | `id`, `page`, `column_count`, `section_count`, `balance`, `col_widths_pt`, `gutter_pt`, `section_gap_pt`, `base_size_pt`, `grid_origin_pt` with `x` and `y`, `layout_container_height_pt`, and `available_height_pt`. The band fields are `top_band_height_pt`, `top_band_y_pt`, `top_band_page`, and their `bottom_band_*` counterparts. Omitted bands have zero height and null origins and pages. |
| `<paper-typoster-section>` | `paper-typoster-section/v2` | `title`, `header_style`, `page`, `column`, `x_pt`, `y_pt`, `width_pt`, `height_pt`, `body_y_pt`, `body_height_pt`, `overflow_x`, and `empty`. A standalone section has `column: null`. |
| `<paper-typoster-card-overflow>` | `paper-typoster-card-overflow/v2` | `component`, `card_index` (one-based input order), `page`, `x_pt`, and `y_pt`. A card row clips paint at each card boundary and exports a record when an unbreakable body exceeds the width inside the inset. |

The grid's `splits` start at 0, end at `section_count`, and give the boundaries of `columns`. `section_heights_pt` holds each section's height at its assigned width. `section_heights_by_column_pt` holds the full matrix, with one row per column and one entry per section. The checker uses the matrix to evaluate reassignment across unequal widths.

Each column records `index`, `start`, `end`, `section_count`, `x_pt`, `y_pt`, `width_pt`, `natural_height_pt`, `rendered_height_pt`, `shortfall_vs_max_pt`, `fill_ratio`, and `overflow_pt`. Shortfall compares natural height to the tallest natural column. The fill ratio is the rendered height divided by `available_height_pt`. When `available_height_pt` is zero, both the exporter and the checker use `page_height_pt` as the denominator. `fit` includes `state`, `max_fill_ratio`, `min_fill_ratio`, `range_ratio`, and `page_overflow_ratio`. The range is the difference between maximum and minimum fill. Page overflow expresses the excess over the available space as a fraction of full page height.

| Fit state | Meaning |
| --- | --- |
| `normal` | The layout fits without flow compression. |
| `overflow` | The bands and columns need more vertical space than the layout has available. |
| `compressed` | A rendered column is shorter than the measured natural height. |

The pixel stage converts the reported rectangles to raster coordinates. Coverage includes the title, columns, spanning bands, and standalone sections. The boxes allow for typographic overhang, with additional vertical room for tall glyphs. Horizontal padding leaves a central strip in each gutter that spans raster pixels. For a tinted title, the full page width above `tint_bottom_pt` belongs to the title background. Side margin checks resume at its lower edge. A footer occupies the bottom margin. The section body geometry determines where to look for content ink. [Testing and diagnostics](TESTING.md)
