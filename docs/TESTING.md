# Testing Paper-Typoster

Use Typst 0.15.0 and Python 3.11 or newer. The Python checks and PNG tools work with the standard library. For faster pixel checks, install Pillow in your Python environment with `python3 -m pip install Pillow`. CI exercises both the accelerated and standard library paths.

## Local checks

```bash
python3 -m unittest discover -s tests -v
scripts/check-theme-contrast
scripts/poster-check examples/poster.typ --profile agent
scripts/poster-check examples/poster-sunset.typ --profile agent
scripts/poster-check examples/poster.typ --input visual-ci=true --profile agent
scripts/poster-check examples/poster-sunset.typ --input visual-ci=true --profile agent
```

The `sky` example uses `clean` and the `sunset` example uses `classic`. Both use the poster font defaults. For each palette, `check-theme-contrast` checks both section heading styles against their backgrounds. It also checks the title, subtitle, affiliation, and conference colors against the darkest gradient stop. Set up the deterministic fonts before running with `visual-ci=true` or comparing a visual baseline. [Fonts and visual maintenance](CUSTOMIZATION.md#fonts-and-language)

The checker queries the document once for telemetry. Pixel mode runs the query and PNG compilation concurrently to check the physical page count and visible ink. This can raise peak memory use. Pixel QA is enabled by `--pixels` under the default human profile and always runs under `--profile agent`. The PNG render uses 48 PPI by default. Use `--save-meta` to retain the input for debugging and `--format json` for a structured report.

```bash
scripts/poster-check examples/poster.typ --pixels --save-meta /tmp/pt-layout.json
python3 scripts/poster-check.py /tmp/pt-layout.json --page-count 1 --format json
```

For an existing JSON file, pass it or pipe it as `-` to the standalone geometry checker. `--page-count` is the actual physical page count when known. The expected count defaults to 1. The geometry checker reports an unknown count if the input provides measurements without a count. To export the same input without the wrapper, run:

```bash
typst eval --root . --in examples/poster.typ --format json \
  'query(selector.or(<paper-typoster-page>, <paper-typoster-title>, <paper-typoster-layout>, <paper-typoster-section>, <paper-typoster-card-overflow>)).map(m => m.value)' \
  > /tmp/pt-layout.json
```

The checker takes an array of Paper-Typoster record values. The wrapper and the command above select the [Paper-Typoster labels](DESIGN.md#v2-telemetry), so posters can include their own metadata.

Pass `--rules FILE` to either command to override selected defaults with TOML. For example, the geometry checker uses `[shortfall.warn]` with `abs_em` and `rel_ratio`, `[page]` with `expected_count`, and `[flow]` with `compression_tolerance_pt` (0.5 pt by default). Geometry and pixel runs apply the same severity policy. [Supported rules and defaults](../scripts/poster-check.py)

## Checker diagnostics

| Finding | Human | Agent | Trigger and action |
| --- | --- | --- | --- |
| `page_count_mismatch` | Error | Error | Physical count differs from expected. `trim_or_merge_sections`. |
| `page_overflow` | Error | Error | Layout declares overflow or a rendered column exceeds the column budget beyond tolerance. `trim_or_merge_sections`. |
| `flow_compression` | Error | Error | A rendered column is shorter than its natural height beyond tolerance. `report_bug`. |
| `section_overflow_x` | Error | Error | A section reports horizontal overflow. `trim_or_wrap_wide_content`. |
| `card_overflow_x` | Error | Error | Unbreakable content exceeds its card's inner width. The report gives the component, card index, page, and position. `trim_or_wrap_wide_content`. |
| `title_overflow` | Error | Error | Title band reports horizontal overflow or occupies more than 28% of the page height. `shorten_title_or_resize_logos`. |
| `empty_section` | Error | Error | A section is marked empty or body height is at most 0.01 pt. `add_content`. |
| `invalid_fit_state` | Error | Error | A recognized fit state contradicts its measurements. `report_bug`. |
| `telemetry_missing` | Error | Error | Page, grid, or expected grid section telemetry is missing. `use_poster_grid`. |
| `render_telemetry_mismatch` | Error | Error | Body ink outside the measured layout reaches the noise threshold, or the rasterized PNG width or height differs from telemetry by more than one pixel. `report_bug`. |
| `column_imbalance` | Warning | Error | A column falls short of the tallest by at least 12 em and 22%. `rebalance_columns`. |
| `edge_ink` | Warning | Error | Ink enters the outer margin region or exceeds the row-peak threshold there. `trim_or_wrap_wide_content`. |
| `gutter_ink` | Warning | Error | Ink intrudes into a vertical column gutter. `trim_or_wrap_wide_content`. |
| `hollow_section` | Warning | Error | A section body has almost no visible content beyond the page and card fills. `add_content`. |
| `style_override_used` | Warning | Error | The explicit base size or a margin is smaller than the preset. `restore_preset_style`. |
| `page_count_unknown` | Warning | Error | Geometry ran without a physical count. `pass_page_count`. |
| `column_shortfall_warn` | Warning | Warning | A column falls short by at least 8 em or 15%. `rebalance_columns`. |
| `column_range_warn` | Warning | Warning | The fill ratio differs by at least 0.15 between the tallest and shortest columns. `rebalance_columns`. |
| `low_fill_ratio` | Warning | Warning | The highest column fill is below 0.65. `add_content_or_enlarge_figures`. |
| `alternative_split_available` | Warning | Warning | Moving a boundary by one section reduces the height range by at least 25%, raises the maximum by at most 8%, and still fits. `rebalance_columns`. |

The pixel stage uses the page fill from telemetry, with a border-color fallback when needed. A `tinted` title record covers the page width from the top edge to `tint_bottom_pt`. A `plain` title or a page with no title keeps the usual margin checks. Titles and logos remain subject to `title_overflow` in both styles. The checker resumes both side margin checks immediately below the gradient. It checks the page edge, the center of each vertical gutter, the reported boxes including standalone sections, and the body of each section. When a footer is present, the bottom margin is excluded from the edge test. The hollow-section check composites the card tint over the page fill and excludes the blended colors at rounded corners.

The checker exits `0` when no diagnostic fails, `1` when a diagnostic fails, and `2` for input or execution errors. `--strict` treats warnings as failures. `--advisory` returns `0` while still reporting fail-level diagnostics and a `fail` summary when applicable. Corrupt input and other input or execution errors still return `2`.

The JSON diagnostic report contains a summary and a `diagnostics` array. Each diagnostic has a `type`, `severity`, `message`, and an `action` slug. Unknown schemas, missing required fields, non-finite measurements, negative dimensions, unknown fit states, and invalid splits are input errors. With `--format json`, input and execution errors reported by the checker use the payload `{"schema": "paper-typoster-check/v2", "error": "<message>"}`.

## Fixtures

| Path | Coverage |
| --- | --- |
| `tests/test_poster_check.py` | Geometry policy, malformed telemetry, expected compiler errors for invalid inputs, and live Typst and pixel checks. |
| `tests/poster-layout-probe.typ` | Live intentionally imbalanced layout. The agent profile reports the imbalance. |
| `tests/fixtures/` | Direct custom themes, asymmetric columns, A0, both style presets, standalone tinted titles, local heading overrides, and invalid layouts for pixel QA. |
| `tests/test_build_universe_package.py` | Package shape, manifest and README validation, matching README quick starts, and committed-ref behavior in temporary Git repositories. |
| `tests/test_poster_geometry.py` | Column balance, style inheritance, physical bleed with different margins, unchanged title height and grid origin, logo and footer slots, and rule spacing. |
| `tests/test_poster_pixels.py` | Title overflow, margin ink below a tinted title, gutter ink, standalone sections, and card checks. |
| `tests/test_render_visuals.py` | Visual render command, atomic publication, baseline filenames, and matching README previews. |
| `tests/visual-baseline/` | Raster references for the two main examples and compact theme cases. |

## Visual comparison

```bash
scripts/render-visuals --jobs 3 /tmp/pt-visual-check
scripts/compare-png tests/visual-baseline /tmp/pt-visual-check --diff-dir /tmp/pt-visual-diff
```

The renderer defaults to one compiler. Use `--jobs 3` to run up to three compilers concurrently, as in CI. The comparator checks the file set and rendered pixels. Open the changed pages and diff images to locate any movement, color change, or font substitution. For an intentional change, review the matching CI renders before adopting them. [Baseline and release workflow](CUSTOMIZATION.md#visual-regression-and-previews)
