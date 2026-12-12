# Changelog

All notable changes to Paper-Typoster are documented here. This log follows [Keep a Changelog](https://keepachangelog.com/) and uses [Semantic Versioning](https://semver.org/).

## [0.2.0]

### Added

- Universe package manifest, initializable three-column starter, and a thumbnail rendered from the starter.
- Independent `style` presets for all palettes, with `title-style` and `header-style` overrides. The tinted title extends a light gradient to the top and side edges.
- Four additional built-in themes (`forest`, `midnight`, `violet`, and `graphite`), direct custom theme dictionaries, and open section headers.
- Portrait `36x48` and portrait and landscape A0/A1 presets, with base sizes selected by preset.
- Fr-weighted column widths, full-width top and bottom bands, and the `min-range` balance objective.
- `takeaway`, `metric`, `stat-strip`, `compare-box`, and `poster-banner`.
- Physical page, title, grid, and section telemetry with a unified geometry and pixel checker.
- CI checks for package boundaries, contrast, API and error fixtures, and visual regression.

### Changed

- The package targets Typst 0.15.0 and uses native Typst for typography, math, and equal-height card layout.
- All built-in themes follow the five-field theme contract. The bar style uses `paper` on `sea`.
- The default `clean` style pairs a tinted title with open headings. Use `style: "classic"` to keep the plain title and solid bars.
- Page and title telemetry record the resolved styles and the lower edge of the title gradient. Pixel checks use this boundary to distinguish the gradient from margin overflow.
- The default balancing objective minimizes maximum column height, using height range to break ties.
- Both main examples use native figures and tables and exercise the same synthetic content.

### Fixed

- The title band gives the subtitle a readable size and separates its lines with dedicated gaps.
- Title overflow checks use the same paragraph settings as the centered title so that long words cannot pass by hyphenating only during measurement.
- Inline code keeps its baseline, and arrow substitutions preserve literal operators inside code.
- Table captions sit above the table while figure captions remain below.

### Removed

- Third-party Typst package dependencies, private macros in the LaTeX table wrapper, and unused PDF assets.
- The original geometry checker and its v1 test harness.

## [0.1.0]

### Added

- Local academic poster template with size presets, a title band, and the `sky` and `sunset` themes.
- Compile-time section measurement and order-preserving column balancing.
- Equal-height textboxes, emphasis helpers, and figure and table caption styling.
- Layout metadata, a geometry checker, and two synthetic public examples.
