# 和弦 Keys CookBook

> 钢琴弹唱手册：和弦、练习、进行、曲目

在线阅读：[shaozheliu.github.io/chords-keys-cookbook](https://shaozheliu.github.io/chords-keys-cookbook/)

---

## 项目简介

零构建、零依赖的原生前端小站：JSON 驱动页面，`docs/` 目录直接作为 GitHub Pages 发布根。

| 模块 | 入口 | 说明 |
|------|------|------|
| **和弦库** | `docs/chords/` | 和弦类型 × 12 调：卡片键盘图 + 手型详解 |
| **每日练习** | `docs/practice/` | 五度圈轮动；和弦、进行、织体三块练习 |
| **和弦进行** | `docs/progressions/` | 进行介绍、组合与 Practice Kit（节奏型 + 按拍手型） |
| **曲目拆解** | `docs/songs/` | 两首样板曲：级数、段落织体、谱面 |

进行练习只保留 **`measures[]` 引用的手型小图**，弹法固定为四分柱式。织体练习看 MusicXML。进行详情页仍保留节奏型 X 谱。

---

## 目录结构

GitHub Pages 发布 **`/docs`**，仓库根只放说明与构建脚本。

```
chords-keys-handbook/
├── README.md
├── scripts/
│   ├── asset_paths.py
│   ├── piano_svg.py
│   ├── gen_*_hand_groups.py          # 手型图 → hands/by-tonic/…
│   ├── gen_card_svgs.py              # 卡片图 → cards/
│   ├── gen_chord_chart.py            # 曲目和弦图
│   ├── gen_chuxian_lead_sheet.py     # 曲目五线谱
│   └── handbook-rhythm-pattern/      # 节奏型 SVG 构建
│
└── docs/                             # 站点根
    ├── index.html
    ├── app/                          # 公共 JS / CSS
    ├── chords/ practice/
    │   progressions/ songs/
    ├── data/                         # chords / practice / progressions / songs / textures
    ├── materials/rhythm/             # 节奏 YAML、拍型表、index.json
    ├── materials/textures/           # 织体源稿 catalog.json
    ├── assets/scores/textures/       # 织体 MusicXML 与裁切后的谱面 SVG
    └── assets/images/
        ├── rhythm/by-progression/{id}/rhythm.svg
        ├── hands/by-tonic/{调}/{色彩}/shape-{n}.svg
        ├── cards/{slug}-{list|hero}.svg
        └── songs/
```

### 各层职责

| 层 | 路径 | 干什么 |
|----|------|--------|
| 表现 | `app/`、各模块 HTML/JS | 页面与交互 |
| 索引 | `data/*.json` | id、文案、图片模板、`measures` 手型引用 |
| 素材 | `materials/rhythm/`、`materials/textures/` | 节奏 YAML、织体源稿 |
| 产物 | `assets/images/`、`assets/scores/textures/` | 节奏 SVG、织体 MusicXML |
| 工具 | `scripts/` | 生成手型、卡片、节奏、曲目图 |

### 图片命名

| 类型 | 路径模式 | 用于 |
|------|----------|------|
| 节奏型 | `rhythm/by-progression/{进行id}/rhythm.svg` | 练习 / 进行 Practice Kit |
| 手型 | `hands/by-tonic/{调}/{色彩}/shape-{n}.svg` | 和弦详情、按拍指法格 |
| 卡片 | `cards/{slug}-list.svg` · `-hero.svg` | 和弦库列表与详情头图 |

`chords.json` 中的 `folder`（如 `m7-chords`）表示手型色彩；`app.js` 映射到 `hands/…/m7/`。

节奏型构建：源稿 `docs/materials/rhythm/by-progression/{id}/score.yaml` → `python scripts/handbook-rhythm-pattern/build_rhythm_patterns.py all`。

---

## 本地预览

```bash
python3 -m http.server 8765 --directory docs
```

需 HTTP 环境才能 `fetch()` JSON。

---

## 数据维护

- **和弦 / 手型**：改 `chords.json`，或运行 `scripts/gen_*_hand_groups.py`、`scripts/gen_card_svgs.py`
- **进行**：改 `progressions.json` 的 `combos.measures` 与 `rhythmSvgTemplate`
- **节奏源稿**：`docs/materials/rhythm/by-progression/` → 构建写入 `assets/images/rhythm/…`
- **曲目**：改 `songs.json`；谱面图用 `scripts/gen_chord_chart.py`、`scripts/gen_chuxian_lead_sheet.py`

模块间通过 id 引用：`measures` 只存 `chordId`，不重复和弦定义。
