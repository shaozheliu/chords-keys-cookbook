# staff-score-prep

Chat assistant that prepares piano accompaniment scores from a local `.ccmz` file.

## What it does

1. Reads a `.ccmz` path inside this cookbook checkout.
2. Converts it to MusicXML with the open-source converter behind https://bszapp.github.io/ccmz-to-midi/ (XML, not MIDI).
3. Saves the piece under `docs/staff-scores/pieces/{song-id}/` with `source/`, `work/`, and `review/`.
4. Reviews treble and bass clefs and corrects a staff only when it is hard to read.
5. Adds chord marks in the book style: `C`, `Am`, `F#m`, `E/G#`, `Cmaj7`, `G7/B`.

Raw conversion stays in `source/converted.musicxml`. Later edits go in `work/`.

## Try it

```bash
npx --yes "@grok/agent-sdk@0.8.4" validate --dir ./staff-score-prep
npx --yes "@grok/agent-sdk@0.8.4" serve --dir ./staff-score-prep --mode single --dev
# playground: http://127.0.0.1:3000/playground
```

Then send a local `.ccmz` path.

This project is not deployed.
