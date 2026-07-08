import sqlite3
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import os
from typing import Optional

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS profiles
             (username text PRIMARY KEY, profile_page text, profile_photo blob)''')

conn.commit()
conn.close()

# Function to connect to the database
def get_db_connection():
    conn = sqlite3.connect('db.sqlite3')
    conn.row_factory = sqlite3.Row
    return conn

# Function to get a profile
def get_profile(username):
    conn = get_db_connection()
    profile = conn.execute('SELECT * FROM profiles WHERE username = ?', (username,)).fetchone()
    conn.close()
    return profile

# Function to create a profile
def create_profile(username, profile_page, profile_photo):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO profiles VALUES (?, ?, ?)', (username, profile_page, profile_photo))
    conn.commit()
    conn.close()

# Function to check if a profile exists
def profile_exists(username):
    conn = get_db_connection()
    profile = conn.execute('SELECT * FROM profiles WHERE username = ?', (username,)).fetchone()
    conn.close()
    return profile is not None

# Endpoint to add a profile
@app.post("/add_profile")
async def add_profile(username: str = Form(...), profile_page: str = Form(...), profile_photo: UploadFile = File(...)):
    if profile_exists(username):
        raise HTTPException(status_code=403, detail="Profile already exists, creation forbidden")
    if not profile_photo.filename.endswith('.png'):
        raise HTTPException(status_code=400, detail="Invalid profile photo format. Only PNG is allowed.")
    create_profile(username, profile_page, await profile_photo.read())
    return {"message": "Profile created successfully"}, 201

# Endpoint to get a profile
@app.get("/profile/{username}")
async def get_user_profile(username: str):
    profile = get_profile(username)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return HTMLResponse(content=profile['profile_page'], media_type="text/html")

# Endpoint to get a profile photo
@app.get("/profile-photo/{username}")
async def get_user_profile_photo(username: str):
    profile = get_profile(username)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile['profile_photo']

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)