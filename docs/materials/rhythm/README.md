# 节奏型素材

按 **和弦进行 id** 分子目录，每进行包含：

- `README.md`（可选）：练习讲法、与 `progressions.json` 的对应关系  
- `score.yaml`：`rhythm-score/1` 源稿  

共用拍型表：`cells/canon.yaml`。构建清单：`index.json`。

产物路径：`docs/assets/images/rhythm/by-progression/{进行id}/`，站点通过 `progressions.json` 的 `rhythmSvgTemplate` 引用。

**构建（必须用 skill 管线，禁止手写 SVG）：**

```bash
pip install -r scripts/requirements-rhythm.txt   # 首次：读 score.yaml
python scripts/handbook-rhythm-pattern/build_rhythm_patterns.py all
# 或单条：… build_rhythm_patterns.py 1645
```

（Agent 改图时读 `.cursor/skills/handbook-rhythm-pattern/SKILL.md`；改完同步到 `scripts/handbook-rhythm-pattern/` 并提交。）

源稿改 `by-progression/{id}/score.yaml`（`rhythm-score/1` + `layout: v2` + `rhythm_cells` 拍型 id），再跑上列命令。

小节数 **> `bars_per_row`**（默认 4）时，SVG **自动换行**成多带谱表，不必挤在一行。可在 score 里写 `bars_per_row: 4` 调整每行小节数。

句型命名与拍型组合见 `patterns/README.md`；附点 / 小切分 / **三连音**（`triplet` / `t3`）等在 `cells/canon.yaml` 注册。**不提供「三个八分」组合**；三连音仅三等分落点 + 括号「3」，不加八分连梁。SVG 每拍标 `label` 俗称。
