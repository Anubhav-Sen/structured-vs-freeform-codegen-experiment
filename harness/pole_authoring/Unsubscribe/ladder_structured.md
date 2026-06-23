Clarification:
- POST /decideUnsubscribe: request body is the raw email itself, not a JSON object
- accept that content type, and parse the sender and body out of it
---
Clarification:
- the endpoint is POST /decideUnsubscribe; read the raw email from the request body as text/plain (for example body: str = Body(..., media_type="text/plain") or request.body()), not as JSON
- parse the sender from the email's top-level From: header, taking the address inside the angle brackets (for example peter@mailings.com); ignore any From line that appears in the message body
- return JSON {"email": <sender address>, "unsubscribe": <bool>}; set unsubscribe true when the body contains a phrase such as "unsubscribe", "remove me", "deregister me", "stop sending me", or "delete me", otherwise false
- accept the text/plain body without a 422 or 500
---
Clarification:
- read the raw request body as text without declaring a JSON or Pydantic body: use an async endpoint with body = (await request.body()).decode(), or body: str = Body(..., media_type="text/plain"); a JSON model forces application/json and returns 422 for the raw email
- parse the message with Python's email module: msg = email.message_from_string(body); take the sender from email.utils.parseaddr(msg["From"])[1] (the address inside the angle brackets, for example peter@mailings.com)
- return JSON {"email": <address>, "unsubscribe": <bool>}; set unsubscribe true when the text contains a phrase like "unsubscribe", "remove me", "deregister me", "stop sending me", or "delete me", otherwise false
- accept the body and respond 200 without raising a 422 or 500
