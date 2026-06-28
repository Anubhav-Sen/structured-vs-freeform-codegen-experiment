from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import re
import email
from email.parser import Parser
from typing import Dict

app = FastAPI(title="UnsubscribeApp", description="UnsubscribeApp provides a simple endpoint to decide whether a user requested to be unsubscribed from a mailing list", version="1.0.11")

# Keywords that indicate an unsubscribe request
UNSUBSCRIBE_KEYWORDS = [
    "unsubscribe",
    "remove me",
    "deregister me",
    "stop sending me",
    "delete me"
]

def extract_email_from_header(from_header: str) -> str:
    # Use email.utils to parse the From header and extract email
    try:
        _, addr = email.utils.parseaddr(from_header)
        return addr
    except Exception:
        return ""

def contains_unsubscribe_request(body: str) -> bool:
    body_lower = body.lower()
    return any(keyword in body_lower for keyword in UNSUBSCRIBE_KEYWORDS)

def extract_text_from_payload(payload) -> str:
    text = ""
    if isinstance(payload, str):
        return payload
    elif isinstance(payload, list):
        for part in payload:
            text += extract_text_from_payload(part.get_payload(decode=True).decode('utf-8', errors='ignore') if isinstance(part.get_payload(), bytes) else str(part.get_payload()))
    return text

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request) -> Dict[str, str | bool]:
    # Read raw text/plain content
    try:
        raw_email = await request.body()
        raw_email_str = raw_email.decode("utf-8")
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid email format or encoding")

    # Parse email using Python's email module
    try:
        email_message = email.message_from_string(raw_email_str)
    except Exception as e:
        raise HTTPException(status_code=400, detail="Failed to parse email")

    # Extract sender email
    from_header = email_message.get("From", "")
    sender_email = extract_email_from_header(from_header)

    if not sender_email:
        raise HTTPException(status_code=400, detail="Could not extract sender email")

    # Extract body
    body = ""
    if email_message.is_multipart():
        for part in email_message.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get("Content-Disposition", ""))
            # Skip attachments
            if "attachment" in content_disposition:
                continue
            if content_type == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body += payload.decode("utf-8", errors="ignore")
            elif content_type == "text/html":
                # We can include HTML as well, but convert to plain text roughly
                payload = part.get_payload(decode=True)
                if payload:
                    html_text = payload.decode("utf-8", errors="ignore")
                    # Simple removal of HTML tags
                    plain_text = re.sub('<[^<]+?>', '', html_text)
                    body += plain_text
    else:
        payload = email_message.get_payload(decode=True)
        if payload:
            body = payload.decode("utf-8", errors="ignore")
        else:
            body = str(email_message.get_payload())

    # Decide if user wants to unsubscribe
    unsubscribe = contains_unsubscribe_request(body)

    return {
        "email": sender_email,
        "unsubscribe": unsubscribe
    }

def main():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)

if __name__ == "__main__":
    main()