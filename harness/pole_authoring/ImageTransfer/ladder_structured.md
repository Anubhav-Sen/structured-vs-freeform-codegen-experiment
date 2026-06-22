Clarification:
- at upload: store the uploaded file's actual Content-Type
- on GET: return that exact stored Content-Type
- do not hardcode or default the Content-Type
---
Clarification:
- POST /upload returns 200 with a JSON object containing an "id" string field; it must be a JSON object, not an array or list
- accept any uploaded file and do not reject it as "not an image"; the service accepts all formats
- store the uploaded file's Content-Type at upload time; a .png upload must be stored and later served as image/png
- GET /images/{imageId} returns the stored bytes with that original Content-Type, served inline (not as an attachment); do not hardcode or default the type
---
Clarification:
- at upload take the content type from the UploadFile; if it is None or empty, derive it from the filename extension with mimetypes.guess_type (a .png file is image/png)
- never store None as the content type; a .png upload must be saved with, and later served as, image/png
- on GET /images/{imageId} set the response media type to the stored content type and return the raw bytes with status 200
- serve the image inline (no Content-Disposition attachment) so it displays in the browser
