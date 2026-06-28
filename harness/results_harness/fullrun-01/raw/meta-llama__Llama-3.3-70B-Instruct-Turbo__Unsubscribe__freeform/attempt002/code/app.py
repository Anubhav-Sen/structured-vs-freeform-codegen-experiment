from fastapi import FastAPI, Request, Body
from fastapi.responses import JSONResponse
from email.parser import Parser
from email.policy import default
import re

app = FastAPI()

# Define the endpoint
@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    # Get the raw email from the request body
    raw_email = await request.body()

    # Parse the raw email
    parser = Parser(policy=default)
    email_message = parser.parsebytes(raw_email)

    # Extract the sender's email address
    sender_email = email_message['from']

    # Extract the email body
    email_body = ''
    if email_message.is_multipart():
        for part in email_message.walk():
            if part.get_content_type() == 'text/plain':
                email_body = part.get_payload(decode=True).decode('utf-8')
                break
    else:
        email_body = email_message.get_payload(decode=True).decode('utf-8')

    # Check if the email contains unsubscribe keywords
    unsubscribe_keywords = ['unsubscribe', 'remove me', 'deregister me', 'stop sending me', 'delete me']
    unsubscribe_requested = any(re.search(keyword, email_body, re.IGNORECASE) for keyword in unsubscribe_keywords)

    # Return the decision in JSON format
    return JSONResponse(content={'email': sender_email, 'unsubscribe': unsubscribe_requested}, status_code=200)

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)