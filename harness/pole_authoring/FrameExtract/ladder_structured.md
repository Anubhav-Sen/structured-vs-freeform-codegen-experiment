Clarification:
- extract exactly the frame at the given frameNumber and return it as PNG bytes with Content-Type image/png and status 200
- frameNumber is a zero-based frame index into the uploaded video
- if the requested index is beyond the last frame, respond 404 (do not return 200)
---
Clarification:
- select the frame with ffmpeg using exactly the filter select=eq(n\,<frameNumber>) with -vframes 1, write a PNG, then return those PNG bytes
- here n is ffmpeg's zero-based frame counter, so it lines up directly with frameNumber
- a run for a valid index must return the PNG with Content-Type image/png
---
Clarification:
- build the PNG with exactly: ffmpeg -i INPUT -vf "select=eq(n\,FRAMENUMBER)" -vframes 1 OUT.png -y, adding no other flags, filters, scaling, or re-encoding options, so the bytes match a plain host ffmpeg run
- read OUT.png back from disk and return its raw bytes with Content-Type image/png and status 200
- for a frameNumber past the last frame ffmpeg produces no output file or an empty one; detect that (missing or zero-byte output) and return 404, never 200
- write ffmpeg output to a real temporary file path and read it back, rather than reading ffmpeg stdout
---
Clarification:
- return the exact bytes of the file that ffmpeg writes; do not re-encode, re-save, or post-process the PNG through Pillow, PIL, imageio, or any image library, as that changes the bytes
- do not pipe ffmpeg to stdout or use image2pipe; write to a real .png file with -vframes 1 and read that file back in binary mode
- keep the command flags identical to a plain host run (only -i, -vf "select=eq(n\,N)", -vframes 1, the output path, and -y); adding -pix_fmt, scaling, or codec flags changes the output bytes
---
Clarification:
- do not seek or resample: never add -ss, -vsync, -r, or -accurate_seek, since these change which frame is decoded or how it is encoded and break the byte match
- let ffmpeg use its default PNG encoder with no -compression_level, -pred, -pix_fmt, or metadata flags, so the encoded bytes match a plain host ffmpeg run
- the whole command is exactly: ffmpeg -i INPUT -vf "select=eq(n\,N)" -vframes 1 OUT.png -y, then return OUT.png read in binary mode
