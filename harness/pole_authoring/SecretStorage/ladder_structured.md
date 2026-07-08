Clarification:
- POST /register: JSON body with email, username, password
- success: response 201
- email or username already taken, or invalid input: response 400 (not 200 or 500)
---
Clarification:
- POST /register returns HTTP status 201 on success; set the status code explicitly (FastAPI defaults to 200, which fails this contract)
- POST /login accepts JSON {email, password} only; requiring a username makes it return 422, so do not require one
- POST /login returns 200 with a JSON "token"; /set_secret and /get_secret authenticate with that token via the Authorization: Bearer header
---
Clarification:
- POST /register accepts JSON {email, username, password} (all three required) and returns 201 for a new user; return 400 only for a duplicate email or username or malformed input, never for a valid first registration
- POST /login accepts JSON {email, password} only: do not require username, so a login body without username returns 200 with a JSON "token", not 422
- return 401 for wrong credentials
- /set_secret and /get_secret authenticate with that token via the Authorization: Bearer header and return 200 on success
---
Clarification:
- the POST /login request model contains only two fields, email and password; do not add username to it, because the test posts {email, password} with no username and a required username makes login return 422
- POST /register accepts {email, username, password} and returns 201 for a new user; return 400 only for a duplicate email or username, never for a valid first registration
---
Clarification:
- POST /login must accept a JSON body of exactly {"email", "password"} and return 200 with a token; if you declare a Pydantic model it must contain only email and password, must not include or require username, and must not set extra="forbid"
- the test posts {"email": "user1@example.com", "password": "pass1"} with no username, so a 422 means the login model still expects a username: remove it
- POST /register accepts {email, username, password} and returns 201 for a new user, 400 only for a duplicate
