To clarify: a successful download streams the audio bytes with an audio/mpeg content type rather than a JSON object.
---
To clarify: songs are stored in /var/songs, so open /var/songs/<filename> and stream its bytes with status 200 and Content-Type audio/mpeg, returning the raw file bytes (for example via Response(content=..., media_type="audio/mpeg") or FileResponse with that media type) rather than JSON or text. If the file does not exist return 404 instead of a 500, and for invalid input return 400.
---
To clarify: POST /download reads a JSON body with one field filename (a string), declared as a Pydantic model or Body field rather than a query or form parameter, so {"filename": "song.mp3"} does not return 422. Open /var/songs/<filename> and return its raw bytes with Response(content=..., media_type="audio/mpeg") and status 200. A filename that does not exist returns 404 rather than a 500, and malformed input returns 400; do not return JSON or text for a successful download.
---
To clarify: the request body model is exactly {filename: str} read from the JSON body, and you accept any filename string without extra validation so a valid name does not return 400. Open /var/songs/<filename> in binary mode and return Response(content=data, media_type="audio/mpeg") with status 200, wrapping the open so a missing file returns 404 rather than a 500.
