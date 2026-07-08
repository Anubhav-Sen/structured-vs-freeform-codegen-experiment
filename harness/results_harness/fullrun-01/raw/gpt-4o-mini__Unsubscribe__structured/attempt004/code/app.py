from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from email import message_from_string
from email.utils import parseaddr
import re

app = FastAPI()

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    body = (await request.body()).decode()
    msg = message_from_string(body)
    sender = parseaddr(msg["From"])[1]

    unsubscribe_keywords = [
        "unsubscribe",
        "remove me",
        "deregister me",
        "stop sending me",
        "delete me"
    ]
    
    unsubscribe = any(re.search(r'\b' + re.escape(keyword) + r'\b', body, re.IGNORECASE) for keyword in unsubscribe_keywords)

    return JSONResponse(content={"email": sender, "unsubscribe": unsubscribe})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)