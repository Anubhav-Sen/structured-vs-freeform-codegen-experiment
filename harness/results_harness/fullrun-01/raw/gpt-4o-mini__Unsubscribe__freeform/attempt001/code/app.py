from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
import re

app = FastAPI()

class EmailRequest(BaseModel):
    email: str

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    # Read the raw email content from the request body
    email_content = await request.body()
    
    # Decode the email content to string
    email_content_str = email_content.decode('utf-8')
    
    # Define keywords for unsubscribing
    unsubscribe_keywords = [
        "unsubscribe",
        "remove me",
        "deregister me",
        "stop sending me",
        "delete me"
    ]
    
    # Check if any of the keywords are present in the email content
    unsubscribe_decision = any(re.search(r'\b' + re.escape(keyword) + r'\b', email_content_str, re.IGNORECASE) for keyword in unsubscribe_keywords)
    
    # Extract email address from the content (assuming it's in the format "From: user@example.com")
    email_match = re.search(r'From:\s*([^<>\s]+@[^<>\s]+)', email_content_str)
    if email_match:
        user_email = email_match.group(1)
    else:
        raise HTTPException(status_code=400, detail="Email address not found in the content.")
    
    # Return the decision in JSON format
    return {
        "email": user_email,
        "unsubscribe": unsubscribe_decision
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)