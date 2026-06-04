# Paper-Typoster

Guidance for AI assistants and contributors working on this repository.

## Project Scope

Paper-Typoster is a Typst academic poster template with measurement-driven layout: it measures every section at compile time and solves an order-preserving partition DP for optimally balanced columns, and exports each column's leftover whitespace as a structured signal an agent can act on to rebalance the layout. The public repository contains the template core, a synthetic minimal example, layout diagnostics, and authoring documentation.

The template is local-first. Users import `paper-typoster.typ` by relative path:

```typst
#import "paper-typoster.typ": *
```

## Public API

| API | Purpose |
|-----|---------|
| `paper-typoster` | Poster entry with size presets, theme selection, page setup, and optional title band |
| `poster-title` | Title band with optional logos, title, subtitle, authors, affiliations, and conference |
| `poster-section` | Header bar and body block |
| `poster-grid` | Order-preserving DP column splitter for flat section lists |
| `textbox` | Highlighted text box component |
| `red` / `bred` / `yellow` / `byellow` | Optional inline emphasis helpers |

## Files

```text
paper-typoster.typ      Facade, re-exporting src/{themes,elements,poster}.typ
src/
  themes.typ            Theme palettes and highlight macros
  elements.typ          Shared show-chain, textbox, captions, list/table styling
  poster.typ            Poster entry, title, section, grid, layout metadata
examples/               Synthetic public examples for sky and sunset themes
examples/figures/       Pre-rendered PDF figures, tables, and SVG logos
assets/preview.png      Preview generated from examples/poster.typ
assets/preview-sunset.png
tools/
  poster-check.py       Layout metadata checker
  poster-rules.toml     Checker thresholds
  wrap_table_standalone.tex
tests/                  Layout diagnostics regression tests
docs/                   Design, authoring, and testing notes
```

## Editing Rules

- Keep public API changes explicit and synchronized across README, docs, examples, and tests.
- Do not add private paper assets, real unpublished figures, institution logos, or source-mapping files to the public repository.
- Keep the minimal example synthetic and self-contained.
- When layout is unbalanced, adjust content in the example. Do not shrink global font size, change margins, add vertical justify, or alter the DP objective to hide the issue.
- Keep `poster-grid` section input flat and in reading order. The grid may choose column breaks, but it must not reorder sections.
- Prefer `*bold*` for poster-scale emphasis. Color helpers are optional and lower priority.

## Verification

Run the smallest meaningful checks after template, example, checker, or docs changes:

```bash
typst compile --root . examples/poster.typ
typst compile --root . examples/poster-sunset.typ
bash tests/run.sh
typst query --root . examples/poster.typ '<paper-typoster-layout>' \
  --field value --one --format json > /tmp/paper-typoster-layout.json
python tools/poster-check.py /tmp/paper-typoster-layout.json --rules tools/poster-rules.toml
```

After visual changes, regenerate the preview:

```bash
typst compile --root . examples/poster.typ assets/preview.png --ppi 60
typst compile --root . examples/poster-sunset.typ assets/preview-sunset.png --ppi 60
```
