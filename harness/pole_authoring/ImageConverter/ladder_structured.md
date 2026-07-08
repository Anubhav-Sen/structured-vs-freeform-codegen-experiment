Clarification:
- the per-frame delay is in milliseconds; each frame plays for exactly that many milliseconds
- the GIF format stores frame duration in hundredths of a second
- a delay of 23 ms must not become 230 ms or 0 ms
---
Clarification:
- respond with the raw GIF bytes and Content-Type image/gif; do not serialize the image into a JSON body (returning bytes as JSON raises "Object of type bytes is not JSON serializable")
- if you build the GIF by invoking a command-line tool, pass each flag and its value as separate arguments (for example "-delay" and its number as two list items, not the single string "-delay 2")
- the frame delay is given in milliseconds; a 23 ms delay maps to 2 or 3 centiseconds in the GIF, not to 230 ms or 0 ms
