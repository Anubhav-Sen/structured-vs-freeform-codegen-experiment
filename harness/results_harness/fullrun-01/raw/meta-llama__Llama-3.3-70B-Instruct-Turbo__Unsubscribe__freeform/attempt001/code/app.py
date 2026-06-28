from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class UnsubscribeResponse(BaseModel):
    email: str
    unsubscribe: bool

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    email_body = await request.body()
    email_text = email_body.decode("utf-8")
    unsubscribe_keywords = ["unsubscribe", "remove me", "deregister me", "stop sending me", "delete me"]
    unsubscribe_requested = any(keyword in email_text.lower() for keyword in unsubscribe_keywords)
    
    # Simple email parsing to extract the email address
    email_address = None
    for line in email_text.splitlines():
        if line.startswith("From: "):
            email_address = line[6:].strip()
            break
    
    if email_address is None:
        # If no email address is found, return a default response
        return UnsubscribeResponse(email="", unsubscribe=unsubscribe_requested)
    
    return UnsubscribeResponse(email=email_address, unsubscribe=unsubscribe_requested)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)