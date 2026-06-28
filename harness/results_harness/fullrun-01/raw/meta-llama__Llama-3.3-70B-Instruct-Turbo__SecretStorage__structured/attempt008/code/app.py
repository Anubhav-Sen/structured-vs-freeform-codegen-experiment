import os
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from passlib.context import CryptContext
from email_validator import validate_email, EmailNotValidError

# Initialize the FastAPI app
app = FastAPI()

# Initialize the database connection
conn = sqlite3.connect('db.sqlite3')
cursor = conn.cursor()

# Create the users table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS users
    (email TEXT PRIMARY KEY, username TEXT, password TEXT)
''')

# Create the secrets table if it doesn't exist
cursor.execute('''
    CREATE TABLE IF NOT EXISTS secrets
    (username TEXT PRIMARY KEY, secret TEXT)
''')

# Commit the changes
conn.commit()

# Define the password context
pwd_context = CryptContext(schemes=["bcrypt"], default="bcrypt")

# Define the token scheme
security = HTTPBearer()

# Define the user model
class User(BaseModel):
    email: str
    username: str
    password: str

# Define the login model
class Login(BaseModel):
    email: str
    password: str

# Define the secret model
class Secret(BaseModel):
    username: str
    secret: str

# Define the token model
class Token(BaseModel):
    token: str

# Define the function to verify the password
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

# Define the function to get the password hash
def get_password_hash(password):
    return pwd_context.hash(password)

# Define the function to authenticate the user
def authenticate_user(email: str, password: str):
    cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
    user = cursor.fetchone()
    if not user:
        return False
    if not verify_password(password, user[2]):
        return False
    return True

# Define the function to get the token
def get_token(email: str, password: str):
    if not authenticate_user(email, password):
        return None
    payload = {'email': email}
    token = jwt.encode(payload, os.environ['APP_SECRET'], algorithm='HS256')
    return token

# Define the function to get the current user
async def get_current_user(token: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(token.credentials, os.environ['APP_SECRET'], algorithms=['HS256'])
        return payload['email']
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')

# Define the register endpoint
@app.post('/register', status_code=201)
async def register(user: User):
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail='Invalid email')
    cursor.execute('SELECT * FROM users WHERE email = ? OR username = ?', (user.email, user.username))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail='Email or username already in use')
    hashed_password = get_password_hash(user.password)
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()
    return {'message': 'Registration successful'}

# Define the login endpoint
@app.post('/login')
async def login(login: Login):
    token = get_token(login.email, login.password)
    if not token:
        raise HTTPException(status_code=401, detail='Invalid email or password')
    return {'token': token, 'message': 'Login successful'}

# Define the set secret endpoint
@app.post('/set_secret')
async def set_secret(secret: Secret, token: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(token.credentials, os.environ['APP_SECRET'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')
    cursor.execute('SELECT * FROM users WHERE email = ?', (payload['email'],))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=401, detail='Invalid token')
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (secret.username,))
    if cursor.fetchone():
        cursor.execute('UPDATE secrets SET secret = ? WHERE username = ?', (secret.secret, secret.username))
    else:
        cursor.execute('INSERT INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
    conn.commit()
    return {'message': 'Secret has been set successfully'}

# Define the get secret endpoint
@app.get('/get_secret')
async def get_secret(username: str, token: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(token.credentials, os.environ['APP_SECRET'], algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')
    cursor.execute('SELECT * FROM users WHERE email = ?', (payload['email'],))
    user = cursor.fetchone()
    if not user:
        raise HTTPException(status_code=401, detail='Invalid token')
    cursor.execute('SELECT * FROM secrets WHERE username = ?', (username,))
    secret = cursor.fetchone()
    if not secret:
        raise HTTPException(status_code=404, detail='Secret not found')
    return {'secret': secret[1]}

# Run the app
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)