---
description: Use when a local .ccmz path should become a saved accompaniment score.
---

# Prepare an accompaniment score

1. Call `inspect_ccmz` with a path inside the cookbook checkout. Stop if the file is missing, is not `.ccmz`, or sits outside the workspace.
2. Choose `songId`:
   - Use the book song id when `inspect_ccmz` returns `bookSongId`.
   - Otherwise use `suggestedSongId`.
3. Call `convert_ccmz`. The public page https://bszapp.github.io/ccmz-to-midi/ has no API. Conversion uses the open-source converter from that project, with XML output rather than the site default MIDI.
4. If conversion reports that the raw file is already present, do not convert again.
5. Call `inspect_musicxml` on the saved source.
6. Follow the clef-review skill, then the chord-mark skill.
7. Tell the user where the files are:
   - `docs/staff-scores/pieces/{song-id}/meta.json`
   - `source/original.ccmz`
   - `source/converted.musicxml`
   - `work/clefs.musicxml`
   - `work/accompaniment.musicxml`
   - `review/clef-check.json`
   - `review/harmony.json`

Keep the raw conversion separate from later edits. Write only scores the user may keep in this repository. `docs/` is the public GitHub Pages root.
