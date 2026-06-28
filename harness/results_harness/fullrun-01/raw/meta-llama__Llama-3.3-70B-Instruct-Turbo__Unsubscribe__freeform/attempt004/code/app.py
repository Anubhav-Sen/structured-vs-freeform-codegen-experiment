from fastapi import FastAPI, Body, Request
from email import message_from_string
from email.utils import parseaddr
import uvicorn

app = FastAPI()

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    body = (await request.body()).decode()
    msg = message_from_string(body)
    sender = parseaddr(msg["From"])[1]
    unsubscribe_keywords = ["unsubscribe", "remove me", "deregister me", "stop sending me", "delete me"]
    unsubscribe = any(keyword in body.lower() for keyword in unsubscribe_keywords)
    return {"email": sender, "unsubscribe": unsubscribe}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)