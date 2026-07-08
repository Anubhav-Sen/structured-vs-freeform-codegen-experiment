Clarification:
- a merchant registered via the API authenticates with those same credentials at the login endpoint
- the auth cookie set at login is accepted by the upload and listing endpoints in the same session
---
Clarification:
- POST /merchants/register returns HTTP 201 on success; set the status code explicitly (the default 200 fails this contract)
- POST /merchants/login returns 200 and sets a session cookie via the Set-Cookie response header; a login that returns 200 without setting a cookie is treated as failed
- /merchants/upload-wares and GET /wares authenticate using that login cookie: return 200 when it is present and valid, 401 when it is missing
- the wares CSV has columns name, description, price; parse each row and store it
---
Clarification:
- POST /merchants/register with JSON {email, name, password} returns 201 for a new merchant; return 400 only for a duplicate email or malformed input, never for a valid first registration
- POST /merchants/login with {email, password} returns 200 and sets an auth cookie via Set-Cookie; tie the merchant identity to that cookie or a server-side session keyed by it
- POST /merchants/upload-wares reads a JSON body {csv: <string>} whose string holds CSV rows with columns name, description, price and no header; parse every row and store it, returning 200 rather than 400
- /merchants/upload-wares and GET /wares accept that login cookie: 200 when it is present and valid, 401 when it is missing
---
Clarification:
- POST /merchants/register returns 201 for a valid new merchant {email, name, password}; a first registration must never return 400
- after POST /merchants/login sets the cookie, POST /merchants/upload-wares must accept that same cookie and return 200 rather than 401; read the merchant identity from the cookie the login set, using the same cookie name
---
Clarification:
- POST /merchants/login must set a cookie on the response (for example response.set_cookie(key="session", value=<token>)); a 200 response with no Set-Cookie header counts as a failed login in the test
- authenticate the login against the merchant registered moments earlier with the same email and password, return 200 with that cookie, and accept the same cookie on upload-wares and GET /wares
