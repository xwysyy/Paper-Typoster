#import "../paper-typoster.typ": *

#let visual-ci = sys.inputs.at("visual-ci", default: "false") == "true"
#let example-fonts = if visual-ci {
  (
    font: ("Liberation Serif", "Noto Serif CJK SC"),
    heading-font: ("Libertinus Sans", "Noto Sans CJK SC"),
    code-font: ("DejaVu Sans Mono", "Noto Sans Mono CJK SC"),
  )
} else {
  (:)
}

#let example-title = (
  title: [Balancing Research Posters by Measuring What Fits],
  subtitle: [An order-preserving layout study on synthetic conference posters],
  authors: [Ada Researcher · Ben Template · Chao Layout · Dana Typesetter],
  affiliations: [Open Example Lab · Department of Reproducible Documents],
  conference: [Poster Systems Workshop 2026],
)

#show: paper-typoster.with(
  ..example-title,
  ..example-fonts,
  theme: "sky",
  header-style: "bar",
  size: "48x36",
  left-logo: image("figures/example-university.svg", height: 2.9in),
  right-logo: image("figures/posterconf.svg", height: 2.9in),
)

#let height-chart(palette) = figure(
  block(
    width: 100%,
    inset: 1em,
    radius: 0.4em,
    fill: palette.skyll,
    {
      let methods = (
        ([Equal count], (94, 59, 48), palette.sky),
        ([Measured], (72, 67, 62), palette.sea),
      )
      let heights = methods.map(((_, values, fill)) => {
        align(bottom, grid(
          columns: (1fr,) * 3,
          column-gutter: 0.55em,
          ..values.map(value => align(bottom, [
            #align(center, text(fill: palette.sea, weight: "bold", [#value%]))
            #block(width: 100%, height: value * 0.063em, fill: fill)
          ])),
        ))
      })
      grid(
        columns: (1fr, 1fr),
        column-gutter: 1.4em,
        row-gutter: 0.5em,
        ..heights,
        ..methods.map(((label, _, _)) => align(center, label)),
      )
    },
  ),
  caption: [Column fill on one mixed-media draft. Bars follow reading order within each method.],
)

#let example-grid(palette) = poster-grid(
  columns: 3,
  top: poster-banner[
    *Research question.* Can compile-time measurement balance a poster under a fixed page budget while preserving the order of its scientific argument?
  ],
  bottom: poster-banner(accent: false)[
    *Reproducibility.* This poster uses synthetic sections, illustrative results, and native Typst figures and tables. The example runs without a data download.
  ],

  poster-section[Problem][
    Section counts are an unreliable proxy for space. Three short prose blocks may occupy less room than a single result section with a table, caption, and several wrapped labels. When the column breaks follow counts alone, a dense result can leave the adjacent column visibly sparse.

    Authors also depend on reading order. A method should precede the results that cite it. A figure and its interpretation should stay close, particularly when the audience is scanning the board from a few feet away.

    #compare-box(
      [Assign the same number of sections to each column. Tall tables and long captions can collect on one side.],
      [Measure complete sections at the target width and choose consecutive groups that fit the page.],
      left-title: [Equal section counts],
      right-title: [Measured section heights],
    )

    We study a fixed three-column canvas so that changes in the vertical balance are attributable to the choice of column boundaries.
  ],

  poster-section[Layout model][
    Let $h_(i,j)$ be the natural height of section $i$ at the width of column $j$, and let $g$ denote the gap between adjacent sections. The height of a nonempty column segment is

    $ H_j(a,b) = sum_(i=a)^b h_(i,j) + (b-a)g. $

    The layout chooses contiguous segments that minimize the largest $H_j$. Among equal maxima, it prefers the smaller tallest-to-shortest difference. A complete solution specifies the cut points and the resulting reading order.

    #textbox(
      [*Measure.* Wrap paragraphs, lists, captions, and component cards at the actual column width.],
      [*Partition.* Reuse the measured heights to evaluate consecutive groups without laying out each candidate poster.],
    )

    #figure(
      grid(
        columns: (1fr, 1fr, 1fr),
        column-gutter: 0.5em,
        ..([A · B], [C], [D · E · F]).map(group => block(
          width: 100%,
          fill: palette.skyll,
          inset: 0.55em,
          radius: 0.3em,
          align(center, text(fill: palette.sea, weight: "bold", group)),
        )),
      ),
      caption: [A possible partition of six sections into three consecutive groups.],
    )

    Width-specific measurement also allows the center column to be wider when a poster needs space for a detailed result.
  ],

  poster-section[What counts as a good fit?][
    We report the *maximum fill* and the *fill spread*. The first tells us how close the tallest column is to the space limit. The second compares the tallest and shortest columns. A low spread can coexist with low fill when all columns are sparse.

    $ "fill"_j = H_j / A quad "spread" = max_j "fill"_j - min_j "fill"_j $

    Here, $A$ is the remaining space after the title and spanning bands. The bands are reserved before balancing, which keeps their space out of the column budget.

    These two measures distinguish a layout with one nearly full column from a layout that consistently fills the page. This matters when comparing drafts with the same content but different boundaries.

    #takeaway(title: [Interpret both measures])[
      Compare fill spread across layouts with the same page budget. Inspect the tallest column separately to judge whether there is room for another figure or a longer conclusion.
    ]

    The layout records the selected cut points and each column's height so that an author can connect a failing measure to the relevant span of sections.
  ],

  poster-section[Experimental design][
    The example models twelve hypothetical drafts with the same topic sequence and two content profiles. Prose-heavy drafts use paragraphs, definitions, and lists. Mixed-media drafts add a compact table, a figure, or a code block in one or more sections.

    Each draft is compared under two layouts. The equal-count baseline distributes section counts as evenly as possible. The measured variant uses the natural height at the chosen column width.

    #compare-box(
      [
        Cross-check that every section appears once and the sequence is preserved. Keep dimensions, fonts, and content fixed within each comparison.
      ],
      [
        Export column fill and the maximum height. Review the shortest column alongside the supplied `start -> end` section indices.
      ],
      left-title: [Controlled inputs],
      right-title: [Recorded outputs],
    )

    The sample is designed to exercise layout behavior. The numbers below describe this synthetic exercise and can be replaced with results from a real study.
  ],

  poster-section[Boundary selection][
    The partition search walks the candidate boundaries from left to right. A segment is feasible for the page when its height is `<= available`; a segment that crosses the limit remains useful for diagnosing an overfull draft.

    ```text
    inputs -> measure each section at column width
    for column in reading_order:
        for end in legal_boundaries:
            evaluate earlier cuts -> update candidates
    if tallest <= available:
        return cuts -> render columns
    ```

    In regular text, measure -> partition -> render describes the three stages of the workflow. Literal operators remain visible inside code.

    #textbox(
      [*Column data.* The stored range identifies which sections contribute to a column's height.],
      [*Page data.* The remaining height captures the space available after the title, banners, and margins.],
    )

    Asymmetric widths change both wrapping and figure sizes. Equal-sized columns share a measurement, while a wider column is measured separately before its candidates are compared.
  ],

  poster-section[Fit checks][
    A height measurement should represent painted content with its real typography. Each sample includes at least one source of uneven vertical space, such as a wrapped caption, a multiline equation, or an unequal pair of cards.

    - *Verify continuity.* Check section order and assigned bounds after choosing the breaks.
    - *Verify geometry.* Compare measured heights with rendered columns and inspect the page for content crossing its margins.
    - *Verify legibility.* Read the caption and table at their intended print size before cutting substantive content.

    #takeaway(title: [Layout review])[
      When one boundary moves, review the sections on both sides. The first section in a column should make sense to a reader who enters there.
    ]

    The same checks apply to a single wide block and to authors' own components, provided the content can be measured at its final width.
  ],

  poster-section[Results][
    #stat-strip(
      metric([12], [synthetic drafts]),
      metric([2], [content profiles]),
      metric([3], [columns per draft]),
    )

    In this illustrative comparison, height-based cuts have their largest effect on drafts with mixed media. A large figure beside two short prose sections makes equal section counts a poor predictor of the fill spread.

    #figure(
      table(
        columns: (1.35fr, 1fr, 1fr),
        table.header([Draft profile], [Equal count], [Measured]),
        [Prose-heavy], [17 pp], [6 pp],
        [Mixed media], [38 pp], [9 pp],
        table.hline(),
        [All drafts], [26 pp], [8 pp],
      ),
      caption: [Illustrative median spread by profile, in percentage points (pp).],
    )

    In the prose-heavy profile, the two methods often agree because the sections have comparable lengths. More heterogeneous drafts give the search meaningful choices about which sections should sit together.
  ],

  poster-section[Case study][
    #height-chart(palette)

    In the illustrated draft, the first column combines a long methods description with a captioned figure. Moving the boundary before the figure distributes the heavier blocks across the next two columns while keeping the figure near its explanation.

    #takeaway(title: [Reading the change])[
      The tallest column falls from 94% to 72% of the available height. The shorter columns absorb the moved material, and the overall reading sequence stays intact.
    ]

    The example also shows why a useful check needs the height of every column. The baseline fits on a page, yet two columns occupy less than two thirds of the available space.
  ],

  poster-section[Implications][
    Measurement is most useful while the poster is still being drafted. Insert the final media and captions early, inspect the reported heights, and revise adjacent blocks when the cut falls in an awkward place.

    #textbox(
      [*For new posters.* Give each section one purpose and keep the important result near its explanation.],
      [*For revisions.* Use the reported section interval to find where a long caption, table, or dense list changed the break.],
    )

    An unbalanced draft can still be scientifically sound. The reported shortfall helps an author decide where another explanatory figure or a concise interpretation would help a visitor follow the argument.

    #takeaway(title: [Next step])[
      Evaluate the same workflow with real poster drafts and record where authors prefer to keep a specific pair of sections together.
    ]

    A study with authors can also test whether height feedback reduces revision time and whether readers find the resulting sequence easier to scan.
  ],
)

#example-grid(themes.sky)
