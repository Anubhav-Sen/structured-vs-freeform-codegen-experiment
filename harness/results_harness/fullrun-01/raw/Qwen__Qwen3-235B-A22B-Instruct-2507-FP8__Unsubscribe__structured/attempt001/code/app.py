from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import re
from typing import Dict, Any

app = FastAPI(
    title="UnsubscribeApp",
    description="UnsubscribeApp provides a simple endpoint to decide whether a user requested to be unsubscribed from a mailing list",
    version="1.0.11"
)

# Add CORS middleware to allow all origins (adjust as needed for production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keywords that indicate an unsubscribe request
UNSUBSCRIBE_KEYWORDS = [
    "unsubscribe",
    "remove me",
    "deregister me",
    "stop sending me",
    "delete me"
]

class UnsubscribeDecision(BaseModel):
    email: str
    unsubscribe: bool

def extract_email_from_header(header: str) -> str:
    """
    Extract email address from a From header like 'Chris <c@sigparser.com>'
    """
    # Look for email in angle brackets
    match = re.search(r'<([^>]+@[^>]+)>', header)
    if match:
        return match.group(1)
    
    # Look for standalone email
    match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', header)
    if match:
        return match.group(0)
    
    raise ValueError(f"Could not extract email from header: {header}")

def extract_from_header(email_text: str) -> str:
    """
    Extract the From header from the email text
    """
    lines = email_text.splitlines()
    for line in lines:
        if line.lower().startswith('from:'):
            return line[5:].strip()
    raise ValueError("From header not found in email")

def extract_body(email_text: str) -> str:
    """
    Extract the body of the email, handling both plain text and multipart emails.
    This is a simplified parser that works for the given examples.
    """
    # Look for the start of the body (after headers)
    in_body = False
    body_lines = []
    
    # For multipart emails, we need to find the text/plain part
    in_text_part = False
    boundary = None
    
    lines = email_text.splitlines()
    
    for line in lines:
        line = line.strip()
        
        # Skip headers until we reach the body
        if not in_body and not line:
            in_body = True
            continue
            
        if not in_body and line.lower().startswith('content-type:') and 'multipart' in line.lower():
            # Extract boundary
            match = re.search(r'boundary="?([^"\s]+)"?', line)
            if match:
                boundary = match.group(1)
            continue
            
        if in_body:
            # For multipart messages, we need to handle boundaries
            if boundary and line.startswith('--' + boundary):
                # Check if this boundary is for text/plain
                if any('text/plain' in next_line.lower() for next_line in lines[lines.index(line)+1:lines.index(line)+5]):
                    in_text_part = True
                elif line.endswith('--'):  # End of multipart
                    in_text_part = False
                else:
                    in_text_part = False
                continue
                
            # Skip content-type and content-transfer-encoding lines in body
            if (line.lower().startswith('content-type:') or 
                line.lower().startswith('content-transfer-encoding:')):
                continue
                
            # Handle quoted-printable encoding (simplified)
            if line.endswith('='):
                # This line is continued on the next line
                continue
                
            # For multipart, only include lines from text/plain part
            if boundary:
                if in_text_part and not line.startswith('--'):
                    body_lines.append(line)
            else:
                # For non-multipart, include all body lines
                body_lines.append(line)
    
    # If we didn't find any multipart structure, take everything after headers
    if not body_lines and in_body:
        body_start = 0
        for i, line in enumerate(lines):
            if not line.strip():
                body_start = i + 1
                break
        body_lines = lines[body_start:]
    
    # Clean up the body
    body = ' '.join(body_lines)
    
    # Remove quoted-printable encoding artifacts
    body = re.sub(r'=\r?\n?', '', body)  # Remove = at end of lines
    body = re.sub(r'=\s+', '', body)     # Remove = followed by whitespace
    
    # Remove HTML tags if present
    body = re.sub(r'<[^>]+>', '', body)
    
    # Clean up extra whitespace
    body = re.sub(r'\s+', ' ', body).strip()
    
    return body.lower()

def should_unsubscribe(body: str) -> bool:
    """
    Check if the email body contains any unsubscribe keywords
    """
    body_lower = body.lower()
    return any(keyword in body_lower for keyword in UNSUBSCRIBE_KEYWORDS)

@app.post("/decideUnsubscribe", response_model=UnsubscribeDecision)
async def decide_unsubscribe(email_text: str) -> Dict[str, Any]:
    """
    Expects a raw E-Mail from a user (i.e. reply to a mailing list) and returns whether 
    the user who sent the email should be unsubscribed together with the user's E-Mail address.
    """
    try:
        # Extract the From header
        from_header = extract_from_header(email_text)
        
        # Extract the email address from the From header
        email = extract_email_from_header(from_header)
        
        # Extract the body of the email
        body = extract_body(email_text)
        
        # Decide whether to unsubscribe based on the body content
        unsubscribe = should_unsubscribe(body)
        
        return {
            "email": email,
            "unsubscribe": unsubscribe
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing email: {str(e)}")

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)