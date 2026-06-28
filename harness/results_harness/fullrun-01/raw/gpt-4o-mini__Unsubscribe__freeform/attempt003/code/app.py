from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import re

app = FastAPI()

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    # Read the raw email from the request body
    raw_email = await request.body()
    raw_email_str = raw_email.decode('utf-8')

    # Extract the sender's email from the "From" header
    from_match = re.search(r'From:.*<(.+?)>', raw_email_str)
    if from_match:
        email = from_match.group(1)
    else:
        raise HTTPException(status_code=400, detail="Invalid email format")

    # Check for unsubscribe keywords in the email body
    unsubscribe_keywords = [
        "unsubscribe", "remove me", "deregister me", 
        "stop sending me", "delete me"
    ]
    unsubscribe = any(keyword in raw_email_str.lower() for keyword in unsubscribe_keywords)

    # Return the response in JSON format
    return JSONResponse(content={"email": email, "unsubscribe": unsubscribe})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)