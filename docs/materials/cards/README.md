# 和弦库卡片图素材

和弦大全列表与详情用的 **键盘构成示意图**（非指法手型）：

`assets/images/cards/{slug}-list.svg` · `{slug}-hero.svg`

`slug` 与 `app.js` 的 `chordSlug()` 一致：

- 大三 / 小三 / 属七挂四：`c-major`、`a-minor`、`c-7sus4`
- 其余：`c7`、`cm7`、`cmaj7`、`csus2`、`csus4`、`cadd9`、`c6`

生成：`python scripts/gen_card_svgs.py`（读取 `docs/data/chords.json`）。
