Clarification:
- record a click: response 201
- each accepted submission increments the stored click count; N submissions yield a count of N
- submissions are not overwritten or de-duplicated
---
Clarification:
- POST /click takes no request body and no parameters; accept an empty POST and return 201
- a required body or field makes the request fail with 422, so declare none
- persist each click with the server's current timestamp; storing a click must not raise a 500
- GET /clicks requires the query parameters date and direction; return 200 with the JSON array of matching clicks, or 404 when none match
