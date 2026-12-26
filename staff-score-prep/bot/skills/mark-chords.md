---
description: Use when a reviewed accompaniment score needs chord marks in the cookbook letter-name style.
---

# Mark chords in book style

Write letter-name symbols used in this book:

- Major: `C`
- Minor: `Am`, `F#m`
- Slash bass: `E/G#`, `G7/B`
- Major seventh: `Cmaj7`
- Dominant seventh: `G7`
- Also used: `Am7`, `G7sus4`, `Asus2`

Place one symbol per harmonic span. Prefer the sung or teaching harmony when the piano texture is thicker than the book progression. Keep slash bass when the left-hand bass is not the root.

Call `apply_chord_marks` with one mark per measure that starts a new harmony. Use the piano part id from `inspect_musicxml`. Put marks on staff 1 unless the score clearly wants them elsewhere.

Record uncertain spans in `notes` and set `confidence` to `low`. Do not invent a chord for a rest-only or unison melody span without saying so.
