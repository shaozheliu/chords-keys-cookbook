---
description: Use when a converted MusicXML piano score needs treble and bass clef review.
---

# Review treble and bass clefs

1. Call `inspect_musicxml` for the piece.
2. Check every part and staff:
   - Written clef sign and line
   - Mid-score clef changes
   - Note range on that staff
   - Octave-shift marks, because conversion may keep experimental 8va
3. Treat a staff as hard to read when notes sit far from the staff for long stretches, the clef is missing, or the written clef disagrees with the staff's range.
4. Leave a wide voicing alone when a pianist can still read it.
5. Call `apply_clef_review`:
   - `readable: true` and no changes when every staff is readable
   - Otherwise pass only the needed `{ partId, staff, sign, line, measure? }` corrections
6. Treble is `G` on line 2. Bass is `F` on line 4.

The converter maps a clef named Treble to G2 and every other name to F4. Do not trust that mapping without checking the notes.
