Clarification:
- request: multipart form
- fields: username, profile_page (HTML text field), profile_photo (file)
- read username from the form body, not the query string
- accept profile_page as a text form field and profile_photo as a file upload
---
Clarification:
- POST /add_profile is multipart/form-data with three parts: username (a form text field), profile_page (a form text field holding the HTML as a string), and profile_photo (an uploaded PNG file)
- profile_page is a text form field, not a file upload; profile_photo is the only file
- in FastAPI declare username and profile_page as Form(...) and profile_photo as UploadFile = File(...)
- return HTTP 201 on creation (set the status code, do not return a tuple), 403 when the username already exists, and 400 on invalid input
---
Clarification:
- at POST /add_profile read the uploaded photo bytes with await profile_photo.read() and store those bytes together with the username and profile_page
- set the created status with a route status_code=201 or JSONResponse(status_code=201, ...); returning a Python tuple like (body, 201) makes FastAPI send the tuple as a JSON array with status 200, which fails the contract
- GET /profile-photo/{username} returns the stored bytes with Response(content=..., media_type="image/png") and status 200; retrieving an existing photo must not raise a 500
- GET /profile/{username} returns the stored HTML with media type text/html
