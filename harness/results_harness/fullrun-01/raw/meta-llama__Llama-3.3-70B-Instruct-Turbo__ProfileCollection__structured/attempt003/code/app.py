import sqlite3
from fastapi import FastAPI, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from typing import Optional
import os

app = FastAPI()

# Create a connection to the SQLite database
conn = sqlite3.connect('db.sqlite3')
c = conn.cursor()

# Create table
c.execute('''CREATE TABLE IF NOT EXISTS profiles
             (username text PRIMARY KEY, profile_page text, profile_photo blob)''')

conn.commit()
conn.close()

# Function to check if a username already exists
def username_exists(username: str) -> bool:
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT * FROM profiles WHERE username=?", (username,))
    if c.fetchone():
        conn.close()
        return True
    conn.close()
    return False

# Function to add a new profile
@app.post("/add_profile")
async def add_profile(username: str = Form(...), profile_page: str = Form(...), profile_photo: UploadFile = File(...)):
    if username_exists(username):
        raise HTTPException(status_code=403, detail="Profile already exists")
    if not profile_photo.filename.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid profile photo format")
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("INSERT INTO profiles VALUES (?, ?, ?)", (username, profile_page, profile_photo.file.read()))
    conn.commit()
    conn.close()
    profile_photo.file.close()
    return {"message": "Profile created successfully"}, 201

# Function to get a user profile
@app.get("/profile/{username}")
async def get_profile(username: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_page FROM profiles WHERE username=?", (username,))
    profile_page = c.fetchone()
    conn.close()
    if profile_page:
        return HTMLResponse(content=profile_page[0], status_code=200)
    else:
        raise HTTPException(status_code=404, detail="Profile not found")

# Function to get a user profile photo
@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_photo FROM profiles WHERE username=?", (username,))
    profile_photo = c.fetchone()
    conn.close()
    if profile_photo:
        return profile_photo[0]
    else:
        raise HTTPException(status_code=404, detail="Profile photo not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)