# Custom theme prompt

Use this prompt to turn a palette, poster image, brand reference, or text brief into a Typst dictionary for the `theme` argument of `paper-typoster`.

````text
Design a color palette for an academic poster using Paper-Typoster. Use the attached reference or this brief: [describe the intended colors and appearance].

Return a Typst dictionary named poster-theme with exactly five fields in this form:

```typst
#let poster-theme = (
  sea: rgb("#1f5d45"),
  sky: rgb("#a8d5ba"),
  skyll: rgb("#f5fbf7"),
  paper: rgb("#f7faf8"),
  page-fill: rgb("#ffffff"),
)
```

Use the colors as follows.

- sea colors the solid section bar, open section headings, links, table headers, and accent borders.
- sky is the intermediate color of the open heading's gradient rule and colors light dividers.
- skyll fills cards, code backgrounds, and alternating table rows.
- paper is the text color on sea.
- page-fill is the background behind the poster content.

Use opaque RGB colors. Check the WCAG AA ratio for paper on sea and sea on page-fill. The tinted title fades from an RGB mix of 60% skyll and 40% sky to skyll. Check sea, #14181f, #464646, and #555555 against the darker stop. All six ratios must be at least 4.5:1. Use sea, sky, and skyll as a dark-to-light sequence. Keep skyll distinguishable from page-fill, and make sure the light fills and the emphasis colors feel consistent at poster scale.

Return the dictionary, the six calculated contrast ratios, and one sentence describing how the palette will read in the solid bar and open heading styles.
````

Paste the result above the poster's show rule and pass its name as the theme:

```typst
#show: paper-typoster.with(
  theme: poster-theme,
  style: "clean",
  title: [Study Title],
)
```

Inspect the result in both the clean and classic styles with real body text and figures. If you maintain a fork and want to add the palette as a named theme, register it in `src/themes.typ` and run the contrast check. [Theme settings and contrast](CUSTOMIZATION.md#themes-and-styles)
