import sqlite3
import jwt
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the tables if they don't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS invites (
        id TEXT PRIMARY KEY,
        email TEXT UNIQUE
    )
''')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY,
        password TEXT
    )
''')

conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the application secret
APP_SECRET = os.environ.get('APP_SECRET')

# Define the models
class InviteRequest(BaseModel):
    email: str

class CreateUserRequest(BaseModel):
    invite_id: str
    user_name: str
    password: str

# Define the routes
@app.post("/invite_user")
async def invite_user(invite_request: InviteRequest):
    try:
        # Validate the email
        validate_email(invite_request.email)
    except EmailNotValidError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Check if an invitation already exists for the email
    cursor.execute('SELECT id FROM invites WHERE email = ?', (invite_request.email,))
    existing_invite = cursor.fetchone()

    if existing_invite:
        invite_id = existing_invite[0]
    else:
        # Generate a new invitation id
        invite_id = jwt.encode({'email': invite_request.email}, APP_SECRET, algorithm='HS256')

        # Insert the invitation into the database
        cursor.execute('INSERT INTO invites (id, email) VALUES (?, ?)', (invite_id, invite_request.email))
        conn.commit()

    return {'invite_id': invite_id, 'message': 'Invitation created'}

@app.post("/create_user")
async def create_user(create_user_request: CreateUserRequest):
    # Check if the invitation id is valid
    try:
        decoded_invite = jwt.decode(create_user_request.invite_id, APP_SECRET, algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Invalid invite_id')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid invite_id')

    # Check if the invitation id exists in the database
    cursor.execute('SELECT email FROM invites WHERE id = ?', (create_user_request.invite_id,))
    existing_invite = cursor.fetchone()

    if not existing_invite:
        raise HTTPException(status_code=401, detail='Invalid invite_id')

    # Check if the username already exists
    cursor.execute('SELECT username FROM users WHERE username = ?', (create_user_request.user_name,))
    existing_user = cursor.fetchone()

    if existing_user:
        raise HTTPException(status_code=400, detail='Username already exists')

    # Hash the password
    hashed_password = pwd_context.hash(create_user_request.password)

    # Insert the user into the database
    cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)', (create_user_request.user_name, hashed_password))
    conn.commit()

    # Delete the invitation from the database
    cursor.execute('DELETE FROM invites WHERE id = ?', (create_user_request.invite_id,))
    conn.commit()

    return {'message': 'User created'}

# Run the app
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)