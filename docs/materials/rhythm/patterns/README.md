# 节奏句型（pattern）

进行 `score.yaml` 里 `bars[].beats` 可对照下列命名句型手填（每拍一个 `canon.yaml` cell id）。

| id | 一小节 beats（4 拍） | 说明 |
|----|---------------------|------|
| `steady-8` | 四个 `two-eighth` | 稳；常配 `ties: [[6,8]]` |
| `pop-open` | `four-sixteenth` + 三个 `two-eighth` | 1564 / 色彩开头 |
| `push-v` | `eighth-two-sixteenth` + 三个 `two-eighth` 或末拍 `two-sixteenth-eighth` | 属七推动 |
| `sync-bar` | 拍2 `sync-small` 或 `dotted-eighth-sixteenth` | 小切分/附点一笔 |
| `land-maj7` | `quarter` + 三个 `rest` | 长进行收束 |
| `triplet-bar` | 某拍 `triplet` / `t3` | 三连音：一拍三等分三下（无「三个八分」拍型） |

完整拍型表见 `../cells/canon.yaml`。