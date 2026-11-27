# Authoring academic posters

Start with the venue's dimensions and print requirements. Set `size` to the matching preset and use the preset margin and base size while laying out the poster. The title band carries the title, optional subtitle, authors, affiliations, conference, and two logos. Put a short research question or main result in the top band and reserve the bottom band for references, a link, or contact information. [Paper sizes and typography](CUSTOMIZATION.md#paper-sizes)

## Organize the argument

Write the main sections in reading order and pass them directly to `poster-grid`. Keep related evidence and explanation in the same `poster-section` when a column break between them would be confusing. Preserve the strength of the underlying claims. An illustrative result, sensitivity check, and validated finding serve different purposes and should be identified accordingly.

```typst
#poster-grid(
  columns: (1fr, 1.35fr, 1fr),
  top: poster-banner[Can a rolling baseline distinguish drift from noise?],
  poster-section[Question][What changes when a sensor warms up?],
  poster-section[Method][Compare the readings with a calibrated reference.],
  poster-section[Evidence][Show the residuals and the uncertainty interval.],
  poster-section[Conclusion][State when the rolling baseline helps.],
  bottom: poster-banner(accent: false)[Data and methods: #link("https://example.org")],
)
```

Use an integer `columns` for equal widths, or fractions to give a figure or wide table more horizontal room. The grid will determine the breaks from the sections and their measurements. `top` and `bottom` both take ordinary content, including a banner or metrics. Use `footer-left`, `footer-center`, or `footer-right` for a short footer in the page margin.

## Choose components by purpose

| Content | Component |
| --- | --- |
| A highlighted explanation or several related cards | `#textbox[Body]` or `#textbox([A], [B])` |
| A key result and why it matters | `#takeaway(title: [Finding])[Body]` |
| A small number of quantitative results | `#stat-strip(metric([12%], [lower error]), metric([48], [traces]))` |
| A before/after or baseline/treatment comparison | `#compare-box([A], [B], left-title: [Before], right-title: [After])` |
| A full-width question or reference strip | `#poster-banner[Body]` |
| A label and short value on opposite sides | `#info[Samples][48]` |

Use `*bold*` for text that needs to stand out at poster scale. Keep an emphasis run short, especially in a dense caption or in a narrow card. Metric labels should say what the values measure. The strip shrinks an oversized value down to a lower limit of 60% of its nominal size, so shorten a label or value that still needs room.

Use visible content for each section. A bare vertical spacer or hidden content may consume height while failing the ink check. Let paragraphs, captions, figures, sections, and components determine their own flow. Resolve crowding by trimming repetition, merging adjacent sections, revising captions, or choosing a column allocation that fits the material. Preserve the preset typography and margins during agent authoring. Avoid hand-positioning prose, padding the body with vertical space, or forcing column bottoms to align.

## Figures and tables

Use a source vector figure when available and give it a caption that remains readable at the print size.

```typst
#figure(
  image("figures/teaser.pdf", width: 100%),
  caption: [Residuals after applying the rolling baseline.],
)
```

Use a native `table` inside `figure` for data that is practical to typeset in Typst. For a LaTeX table that needs to retain its original multirow or booktabs layout, render the table to a tightly cropped PDF and embed it with `kind: table` to get the table caption and counter.

```typst
#figure(
  image("figures/results-table.pdf", width: 100%),
  kind: table,
  caption: [Median error by test site.],
)
```

The source repository includes `tools/wrap_table_standalone.tex` for cropping a LaTeX table. Set its `\TBL` macro to the table source path before loading it. Keep private research assets and source notes in the poster project. Use synthetic or licensed assets in public examples.

## Check and revise

Run the source repository's checker on the authored document. Pass the poster project's root if imports or assets need it. Supply the same `--input` values as the intended compile.

```bash
scripts/poster-check my-poster/main.typ --root my-poster --profile agent --format json
```

The agent profile renders PNGs as part of the check. Use the page, column, or section details to locate each finding and its `action` to guide the next edit. For example, shorten a long section when the action is `trim_or_merge_sections`, wrap or resize a wide item when it is `trim_or_wrap_wide_content`, and restore the preset settings when it is `restore_preset_style`. Investigate `report_bug` against the source telemetry and the render. Its measurements describe a checker or exporter issue that editing content can conceal.

After each correction, rerun the checker and inspect the final PDF. Look at the subtitle, captions, code, and figures at the intended print size. Verify that the reading order still supports the scientific argument. [Diagnostics and exit codes](TESTING.md#checker-diagnostics)
