Clarification:
- registration requires a valid, unused invite
- valid invite: response 201; the invite is then consumed
- missing or already-used invite: rejected
---
Clarification:
- POST /invite_user with JSON {email} returns 200 with {invite_id, message}; only one invitation exists per email, so if the email was already invited return the same existing invite_id rather than a new one
- POST /create_user with JSON {invite_id, user_name, password} returns 200 with {message} on success
- reject an invalid invite_id with 401 and an already-existing user_name with 400
