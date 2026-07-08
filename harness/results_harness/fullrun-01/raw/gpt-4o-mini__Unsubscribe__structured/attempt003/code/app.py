from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import re
from email import message_from_string
from email.utils import parseaddr

app = FastAPI()

UNSUBSCRIBE_KEYWORDS = [
    "unsubscribe",
    "remove me",
    "deregister me",
    "stop sending me",
    "delete me"
]

def should_unsubscribe(email_body: str) -> bool:
    return any(keyword in email_body.lower() for keyword in UNSUBSCRIBE_KEYWORDS)

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    raw_email = await request.body()
    email_message = message_from_string(raw_email.decode('utf-8'))
    
    # Extract the sender's email address from the "From" header
    sender = parseaddr(email_message['From'])[1]
    
    # Check if the email body contains unsubscribe keywords
    email_body = email_message.get_payload(decode=True).decode('utf-8', errors='ignore')
    unsubscribe = should_unsubscribe(email_body)
    
    return JSONResponse(content={"email": sender, "unsubscribe": unsubscribe})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)