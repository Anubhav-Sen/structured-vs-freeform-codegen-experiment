from fastapi import FastAPI, Request, HTTPException
from pydantic import BaseModel
import re

app = FastAPI()

class UnsubscribeResponse(BaseModel):
    email: str
    unsubscribe: bool

@app.post("/decideUnsubscribe", response_model=UnsubscribeResponse)
async def decide_unsubscribe(request: Request):
    # Read the raw email content from the request body
    email_content = await request.body()
    email_content = email_content.decode('utf-8')

    # Extract the email address from the content (assuming it's in the "From" header)
    from_match = re.search(r'From:\s*(.*?)(?:\r\n|\n)', email_content)
    if from_match:
        email = from_match.group(1).strip()
    else:
        raise HTTPException(status_code=400, detail="Email address not found in the content")

    # Check for unsubscribe keywords in the email body
    unsubscribe_keywords = [
        "unsubscribe", "remove me", "deregister me", 
        "stop sending me", "delete me"
    ]
    
    if any(keyword in email_content.lower() for keyword in unsubscribe_keywords):
        return UnsubscribeResponse(email=email, unsubscribe=True)
    
    return UnsubscribeResponse(email=email, unsubscribe=False)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)