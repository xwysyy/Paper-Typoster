# Customizing and maintaining Paper-Typoster

Pass poster-specific choices to `paper-typoster`. The template runtime reads the active theme and heading font in the title, sections, and components.

## Themes and styles

`theme` selects colors. `style` supplies two defaults that can be overridden independently.

| `style` | `title-style` | `header-style` |
| --- | --- | --- |
| `"clean"` (default) | `"tinted"`, a pale gradient extending to the top and sides | `"open"`, a dark heading above a fading rule |
| `"classic"` | `"plain"`, the page background | `"bar"`, light text on a solid bar |

Both options accept `auto` to inherit from the preset. For example, `header-style: "bar"` alone keeps the tinted title. To retain the previous combination of a plain title and solid bars, set `style: "classic"`. A standalone `poster-title([Study Title], title-style: "plain")` overrides the page title style for that band. Use it at the top of the poster and omit the show rule's `title`. An individual section can use `poster-section([Heading], [Body], header-style: "bar")`.

The built-in theme names are `sky`, `sunset`, `forest`, `midnight`, `violet`, and `graphite`. To use a custom palette, pass its dictionary directly in the poster entry.

```typst
#let pine = (
  sea: rgb("#1f5d45"),
  sky: rgb("#a8d5ba"),
  skyll: rgb("#f5fbf7"),
  paper: rgb("#f7faf8"),
  page-fill: white,
)

#show: paper-typoster.with(
  theme: pine,
  style: "classic",
  title-style: "tinted",
  title: [Monitoring Vegetation Recovery],
)
```

All five entries must be colors. Omitting a required field or setting it to `none` or `auto` causes a compile error that names the field.

Use a contrast ratio of at least 4.5:1 for `paper` against `sea` and for `sea` against `page-fill`. For tinted titles, check `sea`, `#14181f`, `#464646`, and `#555555` against the darkest stop of the [title gradient](DESIGN.md#visual-grammar). Keep `skyll` distinguishable from `page-fill` so the component fills are visible. Add or edit named palettes in `src/themes.typ` when maintaining the package or a fork, then run `scripts/check-theme-contrast` and render both styles. [Custom theme prompt](THEME-GENERATOR.md)

## Fonts and language

| Parameter | Default | Use |
| --- | --- | --- |
| `font` | `("Times New Roman", "Noto Serif CJK SC")` | Body, subtitle, authors, and affiliations |
| `heading-font` | `("Libertinus Sans", "Noto Sans CJK SC")` | Headline, conference, section titles, and component headings |
| `code-font` | `("Maple Mono", "Noto Sans Mono CJK SC")` | Inline and block raw code |
| `lang` | `"en"` | Typst text language |

Use `typst fonts` to see available families on the local machine. The initializer uses the embedded Libertinus Serif and DejaVu Sans Mono, so it can compile with `--ignore-system-fonts`. Typst web app users can select fonts available in the web environment.

For deterministic rendering, the examples accept `--input visual-ci=true`. This selects Liberation Serif with Noto Serif CJK SC, Libertinus Sans with Noto Sans CJK SC, and DejaVu Sans Mono with Noto Sans Mono CJK SC. CI installs `fonts-dejavu-core`, `fonts-liberation`, `fonts-noto-cjk`, `fonts-noto-cjk-extra`, and the Libertinus Sans OTFs from the v7.051 release. Local comparisons require the same fonts and renderer. Point Typst to a temporary font directory with `TYPST_FONT_PATHS` when testing an uninstalled set.

## Paper sizes

| `size` | Width × height | Default base size |
| --- | --- | --- |
| `"48x36"` | 48 × 36 in | 26 pt |
| `"60x36"` | 60 × 36 in | 28 pt |
| `"72x36"` | 72 × 36 in | 28 pt |
| `"36x48"` | 36 × 48 in | 26 pt |
| `"24x36"` | 24 × 36 in | 22 pt |
| `"a0"` | 841 × 1189 mm | 26 pt |
| `"a0-landscape"` | 1189 × 841 mm | 26 pt |
| `"a1"` | 594 × 841 mm | 22 pt |
| `"a1-landscape"` | 841 × 594 mm | 22 pt |

The default preset is `"48x36"`. With `base-size: auto`, the preset selects the text size. With `margin: auto`, the poster uses 0.72 in on the left and right and 0.55 in on the top and bottom. Set `paper: (width: 40in, height: 30in)` to use exact custom dimensions. The chosen `size` still supplies the default base size.

The checker can identify explicit base sizes and margins below the defaults. Agent-generated posters should resolve density through content and layout choices. For a printer or venue that requires a smaller margin, set the required margin deliberately and review it under the human profile.

## Visual regression and previews

To render and compare the full regression set locally, follow the [visual comparison commands](TESTING.md#visual-comparison).

`render-visuals` enables `visual-ci=true` and defaults to 48 PPI. It renders `poster-sky-clean.png` and `poster-sunset-classic.png`, one compact `clean` preview per palette, and a second `sunset` preview in `classic`. It publishes the nine images after every compile succeeds. This command previews the same combination of a tinted title and solid section bars as the custom palette example.

```bash
typst compile --root . --input theme=forest --input style=classic \
  --input title-style=tinted --input header-style=auto examples/theme-preview.typ /tmp/pt-mixed.pdf
```

Review the `visual-current` artifact before adopting an intentional change. With no run ID, `scripts/adopt-baseline` uses the authenticated GitHub CLI to check the latest `visual-regression` run on the current branch and requires that it be completed and match local `HEAD`. Pass a run ID to adopt the artifact from another run.

```bash
scripts/adopt-baseline
scripts/adopt-baseline <run-id>
scripts/gen-previews
```

`gen-previews` copies `theme-sunset-clean.png` and `theme-sunset-classic.png` from the adopted set to the matching `assets/preview-sunset-*.png` files. Review the baselines and previews together. When the visual set changes, update the filenames and local reference images together before the first CI run, then adopt the reviewed Ubuntu renders and regenerate the previews. The main README image shows the starter. With `TYPST_PACKAGE_PATH` pointing to the staged package tree, regenerate it with `typst compile --root . --ignore-system-fonts --ppi 60 template/main.typ thumbnail.png`.

The `visual-regression` workflow runs on pushes to `main` and on pull requests that affect the build, tests, or rendering. Both jobs pin Typst 0.15.0. `package-shape` stages the allowlist, checks that both READMEs contain the same quick-start code, compiles the extracted quick start, the starter, and an initialized project, and runs the agent checker on the starter. `render` checks the default examples before installing the CI fonts, then runs unit, contrast, layout, API, panic, and visual regression checks. The workflow uploads `visual-current` whenever the render set is available. A failed comparison also uploads `visual-diff` images when available. [Visual regression workflow](../.github/workflows/visual-regression.yml)

## Universe release staging

Build the package from a clean committed source ref into a new directory outside the repository.

```bash
scripts/build-universe-package /tmp/pt-package-path/preview/paper-typoster/0.2.0 --ref HEAD
```

The builder stages the MIT license, English README, `typst.toml`, `thumbnail.png`, `paper-typoster.typ`, `src/`, and `template/` from Git. Tests, examples, preview assets, development scripts, and supplementary docs stay in the source repository. The builder validates the manifest and the versioned imports in the README and starter. The English README links to tagged source material and uses commands available to package consumers. A successful build prints the commit, output path, file count, byte count, and tree SHA-256.

To verify the user-facing entry points through the package resolver, save the Typst quick-start block from `README.md` to `/tmp/pt-quick-start.typ` and run the following commands.

```bash
typst compile --root . --package-path /tmp/pt-package-path --ignore-system-fonts \
  template/main.typ /tmp/pt-template.pdf
typst compile --root /tmp --package-path /tmp/pt-package-path --ignore-system-fonts \
  /tmp/pt-quick-start.typ /tmp/pt-quick-start.pdf
typst init --package-path /tmp/pt-package-path @preview/paper-typoster:0.2.0 /tmp/pt-init
typst compile --root /tmp/pt-init --package-path /tmp/pt-package-path \
  --ignore-system-fonts /tmp/pt-init/main.typ /tmp/pt-initialized.pdf
scripts/poster-check template/main.typ --package-path /tmp/pt-package-path --profile agent
```

Copy the generated version directory to `packages/preview/paper-typoster/0.2.0/` in the submission checkout. Apply any review fixes to the source repository, then rebuild the generated directory. Publish the matching source tag so the README's preview and documentation links resolve.
