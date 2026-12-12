# Paper-Typoster

简体中文 · [English](./README.md)

Paper-Typoster 用 Typst 排版学术海报。模板先按候选列宽测量每个章节，再在保持阅读顺序的前提下选择分栏位置。编译时会导出页面、标题区、列网格和章节的尺寸与坐标，供版面检查使用。

需要 Typst 0.15.0。模板无需安装其他 Typst 包。

## 预览

![浅色渐变页眉和开放式章节标题的 sky 配色入门海报](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/thumbnail.png)

上图是 `template/main.typ` 生成的三列 `a1-landscape` 入门海报，使用 `sky` 配色和默认的 `clean` 风格。完整的 48 × 36 英寸会议海报见 [示例源码](https://github.com/xwysyy/Paper-Typoster/tree/3bda088aff36cdc6da6aaf516862120799208116/examples)。

## 快速开始

用三列海报模板初始化项目并编译。

```bash
typst init @preview/paper-typoster:0.2.0 my-poster
cd my-poster
typst compile main.typ
```

已有项目可以直接导入模板，并按阅读顺序把章节传给网格。下面的示例和初始化模板均可使用 Typst 内置字体编译。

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

## 组件

| API | 用途 |
| --- | --- |
| `paper-typoster` | 设置纸张、配色、风格、字体、标题区和页脚。 |
| `poster-title` | 生成标题区，可加副标题、会议名、作者、机构和两侧标志。 |
| `poster-section` | 用 `poster-section[标题][正文]` 编写章节。可单独设置 `header-style` 覆盖全局样式。 |
| `poster-grid` | 将按阅读顺序传入的章节自动分栏。`columns: 3` 为三列等宽，`columns: (1fr, 1.35fr, 1fr)` 为中间宽列。`top` 和 `bottom` 跨越所有列。 |
| `textbox` | 突出一块内容，或将多块内容排成等高卡片。 |
| `takeaway` | 用带强调边线的卡片突出结论，可设置标题。 |
| `stat-strip`、`metric` | 横排关键指标与对应说明。 |
| `compare-box` | 并排展示两项可比较的内容。 |
| `poster-banner` | 横跨海报呈现研究问题或参考资料。 |
| `info`、`red`、`bred`、`yellow`、`byellow` | 对齐标签和值，或为短语添加颜色强调。 |

默认尺寸 `48x36` 为 48 × 36 英寸。其他英制预设有 `60x36`、`72x36`、`36x48` 和 `24x36`。ISO 预设包括 `a0`、`a0-landscape`、`a1` 和 `a1-landscape`。用 `paper` 设置自定义尺寸，用 `font`、`heading-font` 和 `code-font` 指定当前环境可用的字体。[预设尺寸与默认字体](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/CUSTOMIZATION.md)

## 配色与风格

用 `theme` 选配色，用 `style` 选风格。两种风格都可以搭配 `"sky"`、`"sunset"`、`"forest"`、`"midnight"`、`"violet"`、`"graphite"` 或自定义配色。下图用同一套 `sunset` 配色对比两种风格。

| `style: "clean"`（默认） | `style: "classic"` |
| --- | --- |
| ![sunset 配色、渐变页眉与开放式章节标题](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/assets/preview-sunset-clean.png) | ![sunset 配色、素底页眉与实底章节标题栏](https://raw.githubusercontent.com/xwysyy/Paper-Typoster/3bda088aff36cdc6da6aaf516862120799208116/assets/preview-sunset-classic.png) |
| `title-style: "tinted"` 将浅色渐变铺到页面上、左、右三边。 | `title-style: "plain"` 让页眉沿用页面底色。 |
| `header-style: "open"` 在章节标题下方加渐隐横线。 | `header-style: "bar"` 将浅色章节标题放在实底色栏中。 |

两个选项默认为 `auto`，各自沿用 `style` 的设置。如果想让渐变页眉搭配实底章节标题栏，只需设置 `header-style: "bar"`。要保留原来的素底页眉和实底章节标题栏，设置 `style: "classic"` 即可。单独调用 `poster-title` 时也可以设置 `title-style`。

自定义配色通过字典传入，包含以下五个必填颜色。

| 字段 | 用途 |
| --- | --- |
| `sea` | 实底标题栏、开放式标题文字、链接、表头和强调色 |
| `sky` | 页眉渐变、章节标题下的渐隐横线和细分隔线 |
| `skyll` | 页眉渐变以及卡片、代码块和表格交替行的底色 |
| `paper` | 实底标题栏和表头的文字颜色 |
| `page-fill` | 页面底色 |

## 文档

- [海报写作与版面检查](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/AUTHORING.md)
- [视觉设计、分栏和遥测](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/DESIGN.md)
- [自定义与发布打包](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/CUSTOMIZATION.md)
- [自定义主题提示词](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/THEME-GENERATOR.md)
- [测试与视觉回归](https://github.com/xwysyy/Paper-Typoster/blob/3bda088aff36cdc6da6aaf516862120799208116/docs/TESTING.md)

主题配色和字体设置沿用 [xwysyy-typst 0.5.0](https://github.com/xwysyy/xwysyy-typst/tree/v0.5.0) 的做法。

## 许可证

[MIT](./LICENSE)
