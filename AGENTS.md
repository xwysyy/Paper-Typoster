# Paper-Typoster

Paper-Typoster is a standalone Typst 0.15.0 academic poster package. Use `@preview/paper-typoster:0.2.0` for package consumers and package resolver tests. Repository examples import `paper-typoster.typ` by relative path.

## Read for the task

- [Authoring](docs/AUTHORING.md) covers section structure, figures, tables, and the generation loop.
- [Design](docs/DESIGN.md) defines the visual grammar, partition objectives, physical geometry, and v2 telemetry.
- [Customization](docs/CUSTOMIZATION.md) covers themes, fonts, presets, visual baselines, and release staging.
- [Testing](docs/TESTING.md) describes the checker profiles, diagnostics, and regression fixtures.

## Generate a poster

Start with the venue's paper size and keep the preset typography and margins while fitting the content. Pass a flat list of `poster-section` blocks to `poster-grid` in reading order. Use `takeaway` for conclusions, `stat-strip` with `metric` for quantitative findings, `compare-box` for a direct comparison, and `textbox` for highlighted paragraphs or peer cards. Use the grid's `top` and `bottom` arguments for spanning content such as a research question or references.

Keep figures, captions, and the scientific claims they support together. Choose substantive content over spacers or hidden blocks. Fix an unbalanced layout by trimming, merging, reordering related material, or giving wide content a suitable column. Preserve the reading order when making a revision. Avoid absolute body positioning, large hand-written vertical gaps, forced vertical justification, and smaller fonts or margins used to fit excess content.

Run the agent checker on the final inputs and use each diagnostic's `action`. This profile always renders pixels. Investigate any `report_bug` finding by comparing the export with the real page. After corrections, rerun the check and inspect the rendered poster.

```bash
scripts/poster-check path/to/poster.typ --profile agent --format json
```

Keep public examples synthetic and self-contained. Private paper assets, institutional marks, and source maps belong in the authoring project.

## Maintain the package

| Area | Source |
| --- | --- |
| Facade and release contract | `paper-typoster.typ`, `typst.toml` |
| Palettes and inline emphasis | `src/themes.typ` |
| Typography, cards, table and code styling | `src/elements.typ` |
| Page, title, sections, partition, v2 geometry | `src/poster.typ` |
| Main examples, theme preview, and starter | `examples/`, `template/main.typ` |
| Geometry and pixel checks | `scripts/poster-check.py`, `scripts/poster-check` |
| CI, baselines, and release staging | `.github/workflows/visual-regression.yml`, `scripts/`, `tests/` |

Keep the facade and core free of third-party Typst dependencies. Built-in palettes share `sea`, `sky`, `skyll`, `paper`, and `page-fill`. Keep measurements and placed content consistent, especially for unequal column widths, spanning bands, and equal-height cards. Update the telemetry parser and pixel geometry together when a field changes. Maintain literal inline and block code when editing the arrow rules.

Synchronize API changes with the two READMEs, examples, docs, and fixtures. Keep the English README usable from the Universe package. Link to source-only material through the release tag, and keep the README import, starter import, and manifest version in agreement. Stage releases with the allowlist builder from a clean committed ref outside the repository.

## Verify changes

Compile the public examples after runtime or example changes. Run the checker and Python tests when touching layout, telemetry, or tooling.

```bash
typst compile --root . examples/poster.typ /tmp/pt-sky.pdf
typst compile --root . examples/poster-sunset.typ /tmp/pt-sunset.pdf
scripts/poster-check examples/poster.typ --profile agent
scripts/poster-check examples/poster-sunset.typ --profile agent
scripts/check-theme-contrast
python3 -m unittest discover -s tests -v
```

For visual changes, render with the deterministic fonts and compare the baseline. Review the matching CI artifact for intentional changes, adopt it with `scripts/adopt-baseline`, and refresh the README images with `scripts/gen-previews`. Check the packaged template and README quick start through the local package resolver before release.

```bash
scripts/render-visuals /tmp/pt-visual-current
scripts/compare-png tests/visual-baseline /tmp/pt-visual-current --diff-dir /tmp/pt-visual-diff
```
