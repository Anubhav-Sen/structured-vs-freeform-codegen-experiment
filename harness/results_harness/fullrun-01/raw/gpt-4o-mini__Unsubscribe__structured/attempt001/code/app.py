from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import re

app = FastAPI()

class UnsubscribeRequest(BaseModel):
    email_body: str

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: UnsubscribeRequest):
    email_body = request.email_body.lower()
    unsubscribe_keywords = [
        "unsubscribe",
        "remove me",
        "deregister me",
        "stop sending me",
        "delete me"
    ]
    
    # Check if any of the unsubscribe keywords are in the email body
    should_unsubscribe = any(keyword in email_body for keyword in unsubscribe_keywords)
    
    # Extract email address from the email body
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', email_body)
    if email_match:
        email = email_match.group(0)
    else:
        raise HTTPException(status_code=400, detail="Email address not found in the body.")
    
    return {"email": email, "unsubscribe": should_unsubscribe}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)