"""Write video/SCRIPT.md from the caption list in render.py, so the two can never differ."""
import re
from pathlib import Path

import render

WHO = {(18.0, 22.0): "clip 1", (48.6, 54.9): "clip 2", (73.8, 78.8): "clip 3"}
rows = []
for a, b, text in render.CAPTIONS:
    line = re.sub(r"\*", "", text).replace("\n", " ")
    where = next((w for (p, q), w in WHO.items() if p <= a < q), "")
    rows.append(f"| {a:.1f} to {b:.1f} | {line} | {where} |")
words = sum(len(r[2].replace("*", "").split()) for r in render.CAPTIONS)
Path(__file__).with_name("SCRIPT.md").write_text(f"""# Script and shot list

Length: 84 seconds. {words} words, so speak slowly. The captions on screen are the script.
Read it like you are telling a friend a strange story, not like a lesson. Leave the pauses.

| Seconds | Line | On camera |
| --- | --- | --- |
{chr(10).join(rows)}

## Three shots to film in your room
Phone upright, 1080x1920 or 4K, 30 frames a second, lights low. Film each shot for 10 seconds or more and keep still for a second at both ends.

1. **Clip 1 (4 seconds).** Desk at night. Only the laptop lights your face. You open an old page or a book. Say: "Scholars never fully agreed. So I went looking."
2. **Clip 2 (6.3 seconds).** Close shot. A sheet of paper with 612 and 613 written on it. You look at it, then away from the screen, thinking.
3. **Clip 3 (5 seconds).** At the window or on the roof. Start on your face, then you look up at the sky. Never film the Sun itself.

Voice: record all the lines once in a quiet room, phone 20 cm away, a blanket or curtain nearby. One long take is fine.

Send the three clips and the voice file, and they go into the marked spaces.
""")
