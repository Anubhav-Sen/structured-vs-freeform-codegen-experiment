import os
import jwt
import sqlite3
from fastapi import FastAPI, HTTPException, Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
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

# Define the authentication function
def authenticate_user(email: str, password: str):
    cursor.execute('SELECT password FROM users WHERE email = ?', (email,))
    stored_password = cursor.fetchone()
    if stored_password and pwd_context.verify(password, stored_password[0]):
        return True
    return False

# Define the token verification function
def verify_token(token: str):
    try:
        payload = jwt.decode(token, os.environ['APP_SECRET'], algorithms=['HS256'])
        return payload['email']
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail='Token has expired')
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail='Invalid token')

# Define the dependency for token verification
def get_current_user(token: HTTPAuthorizationCredentials = Depends(security)):
    email = verify_token(token.credentials)
    cursor.execute('SELECT username FROM users WHERE email = ?', (email,))
    username = cursor.fetchone()
    if username:
        return username[0]
    raise HTTPException(status_code=401, detail='Invalid token')

# Define the registration endpoint
@app.post('/register', status_code=201)
def register(user: User):
    try:
        validate_email(user.email)
    except EmailNotValidError:
        raise HTTPException(status_code=400, detail='Invalid email')
    cursor.execute('SELECT * FROM users WHERE email = ? OR username = ?', (user.email, user.username))
    if cursor.fetchone():
        raise HTTPException(status_code=400, detail='Email or username already taken')
    hashed_password = pwd_context.hash(user.password)
    cursor.execute('INSERT INTO users (email, username, password) VALUES (?, ?, ?)', (user.email, user.username, hashed_password))
    conn.commit()
    return {'message': 'Registration successful'}

# Define the login endpoint
@app.post('/login')
def login(login: Login):
    if authenticate_user(login.email, login.password):
        payload = {'email': login.email}
        token = jwt.encode(payload, os.environ['APP_SECRET'], algorithm='HS256')
        return {'token': token, 'message': 'Login successful'}
    raise HTTPException(status_code=401, detail='Invalid email or password')

# Define the set secret endpoint
@app.post('/set_secret')
def set_secret(secret: Secret, username: str = Depends(get_current_user)):
    if username == secret.username:
        cursor.execute('INSERT OR REPLACE INTO secrets (username, secret) VALUES (?, ?)', (secret.username, secret.secret))
        conn.commit()
        return {'message': 'Secret has been set successfully'}
    raise HTTPException(status_code=401, detail='Invalid authentication token')

# Define the get secret endpoint
@app.get('/get_secret')
def get_secret(username: str, current_user: str = Depends(get_current_user)):
    if username == current_user:
        cursor.execute('SELECT secret FROM secrets WHERE username = ?', (username,))
        secret = cursor.fetchone()
        if secret:
            return {'secret': secret[0]}
        raise HTTPException(status_code=404, detail='Secret not found')
    raise HTTPException(status_code=401, detail='Invalid authentication token')

# Run the app
if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=5000)