from fastapi import FastAPI, Request
from email.parser import Parser
from email.policy import default
import re

app = FastAPI()

def parse_email(email_string):
    parser = Parser(policy=default)
    email = parser.parsestr(email_string)
    sender = email['From']
    body = ''
    if email.is_multipart():
        for part in email.walk():
            if part.get_content_type() == 'text/plain':
                body = part.get_payload(decode=True).decode('utf-8')
                break
    else:
        body = email.get_payload(decode=True).decode('utf-8')
    return sender, body

def check_unsubscribe(body):
    unsubscribe_keywords = ['unsubscribe', 'remove me', 'deregister me', 'stop sending me', 'delete me']
    for keyword in unsubscribe_keywords:
        if re.search(keyword, body, re.IGNORECASE):
            return True
    return False

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(request: Request):
    email_string = await request.body()
    sender, body = parse_email(email_string.decode('utf-8'))
    email_address = sender.split('<')[-1].split('>')[0]
    unsubscribe = check_unsubscribe(body)
    return {'email': email_address, 'unsubscribe': unsubscribe}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)