# 五线谱曲目

弹唱伴奏谱放在 [`pieces/`](./pieces/) 下，一首曲子一个目录。

```
pieces/{song-id}/
  meta.json
  source/original.ccmz
  source/converted.musicxml
  work/clefs.musicxml
  work/accompaniment.musicxml
  review/clef-check.json
  review/harmony.json
```

- `source/converted.musicxml` 是转换原稿，不覆盖。
- `work/clefs.musicxml` 是高低音谱号检查后的副本。
- `work/accompaniment.musicxml` 是加上和弦标记的伴奏谱。
- 和弦写法跟手册一致：`C`、`Am`、`F#m`、`E/G#`、`Cmaj7`、`G7/B`。
