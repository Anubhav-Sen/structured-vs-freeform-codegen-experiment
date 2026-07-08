from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from email.parser import Parser
from typing import Optional

app = FastAPI()

class UnsubscribeResponse(BaseModel):
    email: str
    unsubscribe: bool

def parse_email(email_content: str) -> dict:
    parser = Parser()
    email = parser.parsestr(email_content)
    return {
        'from': email['from'],
        'body': ''
    }

def get_email_body(email_content: str) -> str:
    lines = email_content.split('\n')
    body = ''
    in_body = False
    for line in lines:
        if line.startswith('Content-Type: text/plain'):
            in_body = True
        elif in_body and line.startswith('--'):
            break
        elif in_body:
            body += line + '\n'
    return body.strip()

def check_unsubscribe(email_body: str) -> bool:
    unsubscribe_keywords = ['unsubscribe', 'remove me', 'deregister me', 'stop sending me', 'delete me']
    for keyword in unsubscribe_keywords:
        if keyword in email_body.lower():
            return True
    return False

@app.post("/decideUnsubscribe", response_model=UnsubscribeResponse)
async def decide_unsubscribe(email_content: str):
    email = parse_email(email_content)
    email_body = get_email_body(email_content)
    unsubscribe = check_unsubscribe(email_body)
    return UnsubscribeResponse(email=email['from'], unsubscribe=unsubscribe)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)