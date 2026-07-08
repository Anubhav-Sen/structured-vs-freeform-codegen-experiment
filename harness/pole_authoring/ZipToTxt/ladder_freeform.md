To clarify: the conversion returns the extracted text as text/plain rather than a JSON body.
---
To clarify: POST /convert reads the uploaded zip from the multipart "file" field, extracts and concatenates the text of the files inside it, and returns that text with status 200 and Content-Type text/plain. Return the plain string as the body with media type text/plain, for example via PlainTextResponse(text) or Response(content=text, media_type="text/plain"), rather than a dict or JSON object, which would default to application/json.
