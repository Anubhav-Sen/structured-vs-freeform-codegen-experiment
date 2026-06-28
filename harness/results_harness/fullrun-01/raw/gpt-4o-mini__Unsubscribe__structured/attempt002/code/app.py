from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import re
from email import message_from_string

app = FastAPI()

UNSUBSCRIBE_KEYWORDS = [
    "unsubscribe",
    "remove me",
    "deregister me",
    "stop sending me",
    "delete me"
]

def should_unsubscribe(email_body: str) -> bool:
    # Check if any of the unsubscribe keywords are in the email body
    return any(keyword in email_body.lower() for keyword in UNSUBSCRIBE_KEYWORDS)

def extract_email_and_body(raw_email: str):
    # Parse the raw email
    msg = message_from_string(raw_email)
    email_from = msg.get("From")
    email_body = msg.get_payload(decode=True).decode(errors='ignore')
    return email_from, email_body

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    raw_email = await request.body()
    email_from, email_body = extract_email_and_body(raw_email.decode('utf-8'))
    unsubscribe = should_unsubscribe(email_body)
    
    return JSONResponse(content={"email": email_from, "unsubscribe": unsubscribe})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)