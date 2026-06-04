# Layout Diagnostics Tests

The regression suite validates `tools/poster-check.py`. The checker reads metadata exported by `poster-grid` and reports column imbalance, rendered-flow compression, and related layout findings.

## Run

```bash
bash tests/run.sh
```

The suite prints `ALL PASS` with exit code `0`, or `FAILURES` with exit code `1`.

## Files

- `run.sh`: compiles the synthetic probe, queries layout metadata, then runs the checker
- `poster-layout-probe.typ`: synthetic poster with intentionally uneven section heights
- `fixtures/layout-balanced.json`: balanced three-column metadata
- `fixtures/layout-uneven.json`: uneven column metadata
- `fixtures/layout-compressed.json`: rendered height below natural height

The fixture JSON files bypass Typst compilation and test checker logic directly.

## Expected Exit Codes

| 样本 | 退出码 | 触发 |
|------|--------|------|
| probe | 1 | intentionally uneven columns |
| balanced | 0 | pass |
| uneven | 1 | visual-balance failure |
| compressed | 1 | rendered-flow compression |

The probe, uneven, and compressed cases are intentionally bad layouts. The suite passes when each command returns its expected code.

## Reference

- `tools/poster-check.py`、`tools/poster-rules.toml`
- `docs/DESIGN.md`
