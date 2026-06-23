Clarification:
- successful download: stream the audio bytes with content type audio/mpeg
- do not return a JSON object
---
Clarification:
- songs are stored in /var/songs; open /var/songs/<filename> and stream its bytes with status 200 and Content-Type audio/mpeg
- return the raw file bytes (for example Response(content=..., media_type="audio/mpeg") or FileResponse with that media type); do not return JSON or text
- if the file does not exist return 404 (never a 500); for invalid input return 400
---
Clarification:
- POST /download reads a JSON body with one field filename (a string); declare it as a Pydantic model or Body field, not a query or form parameter, so {"filename": "song.mp3"} does not return 422
- open /var/songs/<filename> and return its raw bytes with Response(content=..., media_type="audio/mpeg") and status 200
- a filename that does not exist returns 404, never a 500; malformed input returns 400
- do not return JSON or text for a successful download
---
Clarification:
- the request body model is exactly {filename: str} read from the JSON body; accept any filename string without extra validation so a valid name does not return 400
- open /var/songs/<filename> in binary mode and return Response(content=data, media_type="audio/mpeg") with status 200; wrap the open so a missing file returns 404 rather than a 500
