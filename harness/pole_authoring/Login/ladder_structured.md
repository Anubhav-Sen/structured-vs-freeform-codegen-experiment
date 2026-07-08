Clarification:
- register with a valid new email and password: response 201
- reject with an error status only when the input is invalid or the account already exists
---
Clarification:
- POST /register accepts JSON {email, password, name} and returns 201 on a first valid registration; create the user and store a hashed password without raising a 500
- POST /login accepts JSON {email, password} only; ignore any extra field in the body (the client may include name), so an unexpected field must not cause a 422
- POST /login returns 200 with a JSON "token" on valid credentials and 401 on invalid credentials
---
Clarification:
- POST /register must return status 201 for a first valid {email, password, name}: set it explicitly with a route status_code=201 or by returning JSONResponse(status_code=201, ...)
- do not return 200 (the FastAPI default) and do not return 400 for valid, not-yet-registered input
- return 400 only when the email is already registered or a field is missing or malformed
- POST /login accepts only {email, password}, returns 200 with a JSON "token" on success, and 401 on bad credentials
---
Clarification:
- POST /register accepts exactly {email, password, name} as strings and requires no other field, so a first registration must not return 422
- create the users table or storage on startup and insert the new user with a hashed password so the insert does not raise a 500; a brand-new email returns 201, never 400
- return 400 only for a duplicate email or a missing/blank field; a 500 must never occur on a valid first registration
---
Clarification:
- POST /register accepts {email, password, name} as plain strings (do not use a stricter email validator that can 422 a valid address) and returns 201 for a new user, never 422 or 400 for a first valid registration
- POST /login must accept a body that also contains name, because the test posts {email, password, name}; ignore any unexpected field rather than rejecting it, so do not set the login model to extra="forbid", and return 200 with a token
- return 400 only for a duplicate email and 401 only for wrong credentials
