Clarification:
- post a message: requires content and username
- list messages: query parameters are optional; absent means unfiltered
- list messages: response content type text/html
---
Clarification:
- GET /messages: the sort parameter accepts asc or desc case-insensitively (the client may send lowercase); do not reject a value just because it is not uppercase
- GET /messages: limit and offset arrive as query strings; parse them as integers, and all three query parameters are optional
- GET /messages: return 200 with a text/html body; do not raise a 500
- POST /messages: the body is exactly content and username (both strings); require no other field and return 200
---
Clarification:
- apply offset and then limit to the sorted message list: offset skips that many messages from the start and limit caps how many are returned
- with sort=asc and offset=1 the oldest message is skipped and must not appear in the HTML; with sort=asc and limit=1 only the first message appears and the rest must not
- parse limit and offset as integers with defaults (limit 10, offset 0) and never raise a 500 on GET /messages
- store and render content and username as text so posting then listing round-trips the exact message strings
