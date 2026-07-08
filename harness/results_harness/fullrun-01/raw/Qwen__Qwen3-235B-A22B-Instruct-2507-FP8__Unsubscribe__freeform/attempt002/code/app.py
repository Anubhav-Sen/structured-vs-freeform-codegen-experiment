from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import re
import email
from typing import Dict

app = FastAPI()

# Keywords that indicate an unsubscribe request
UNSUBSCRIBE_KEYWORDS = [
    "unsubscribe",
    "remove me",
    "deregister me",
    "stop sending me",
    "delete me"
]

def extract_email_address(raw_email_text: str) -> str:
    # Parse the raw email
    message = email.message_from_string(raw_email_text)
    from_header = message.get("From", "")
    
    # Use email.utils to parse the From header
    from_name, from_addr = email.utils.parseaddr(from_header)
    
    if not from_addr:
        raise ValueError("Could not extract email address from From header")
    
    return from_addr

def contains_unsubscribe_request(body: str) -> bool:
    body_lower = body.lower()
    return any(keyword in body_lower for keyword in UNSUBSCRIBE_KEYWORDS)

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    # Read the raw body as text/plain
    raw_email = await request.body()
    raw_email_text = raw_email.decode("utf-8")
    
    try:
        # Extract sender email
        sender_email = extract_email_address(raw_email_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Parse the email to get the body
    message = email.message_from_string(raw_email_text)
    body = ""
    
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="ignore")
                break
    else:
        payload = message.get_payload(decode=True)
        if payload:
            body = payload.decode("utf-8", errors="ignore")
        else:
            body = message.get_payload()
    
    # Decide if user wants to unsubscribe
    unsubscribe = contains_unsubscribe_request(body)
    
    # Return JSON response
    return JSONResponse(
        content={
            "email": sender_email,
            "unsubscribe": unsubscribe
        },
        status_code=200
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)