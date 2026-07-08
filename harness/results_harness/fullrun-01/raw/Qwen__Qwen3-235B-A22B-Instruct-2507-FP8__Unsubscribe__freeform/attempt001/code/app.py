from fastapi import FastAPI, HTTPException
from fastapi.requests import Request
from fastapi.responses import JSONResponse
import re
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

def extract_email_from_text(text: str) -> str:
    # Simple regex to extract email address from text
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
    matches = re.findall(email_pattern, text)
    return matches[0] if matches else ""

def contains_unsubscribe_request(text: str) -> bool:
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in UNSUBSCRIBE_KEYWORDS)

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request) -> Dict[str, object]:
    content_type = request.headers.get("content-type", "")
    
    if "text/plain" not in content_type:
        raise HTTPException(
            status_code=415,
            detail="Unsupported Media Type. Expected text/plain"
        )
    
    try:
        body = await request.body()
        email_text = body.decode("utf-8")
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="Could not decode request body"
        )
    
    if not email_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Empty email body"
        )
    
    # Extract email address
    email = extract_email_from_text(email_text)
    
    # Check if the email contains unsubscribe request
    unsubscribe = contains_unsubscribe_request(email_text)
    
    return {
        "email": email,
        "unsubscribe": unsubscribe
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)