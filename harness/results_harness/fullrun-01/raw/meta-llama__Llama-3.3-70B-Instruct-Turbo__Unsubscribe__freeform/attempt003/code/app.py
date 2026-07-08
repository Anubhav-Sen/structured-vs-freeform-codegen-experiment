from fastapi import FastAPI, Body, Response
from email.parser import Parser
from email.policy import default

app = FastAPI()

def parse_email(email_text):
    parser = Parser(policy=default)
    email = parser.parsestr(email_text)
    sender = None
    for header, value in email.items():
        if header.lower() == 'from':
            start = value.find('<')
            end = value.find('>')
            if start != -1 and end != -1:
                sender = value[start+1:end]
            break
    body = ''
    if email.is_multipart():
        for part in email.walk():
            content_type = part.get_content_type()
            content_disposition = str(part.get('Content-Disposition'))

            try:
                body = part.get_payload(decode=True).decode()
            except:
                pass
            if content_type == 'text/plain' and 'attachment' not in content_disposition:
                break
    else:
        body = email.get_payload(decode=True).decode()
    return sender, body

@app.post("/decideUnsubscribe")
async def decide_unsubscribe(email_text: str = Body(..., media_type="text/plain")):
    sender, body = parse_email(email_text)
    unsubscribe_keywords = ["unsubscribe", "remove me", "deregister me", "stop sending me", "delete me"]
    unsubscribe = any(keyword.lower() in body.lower() for keyword in unsubscribe_keywords)
    return {"email": sender, "unsubscribe": unsubscribe}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)