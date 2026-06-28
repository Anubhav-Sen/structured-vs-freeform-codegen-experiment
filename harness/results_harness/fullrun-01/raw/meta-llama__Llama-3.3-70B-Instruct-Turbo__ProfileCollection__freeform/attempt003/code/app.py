import sqlite3
from fastapi import FastAPI, Form, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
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

# Function to check if a profile exists
def profile_exists(username: str) -> bool:
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT * FROM profiles WHERE username=?", (username,))
    if c.fetchone():
        conn.close()
        return True
    conn.close()
    return False

# Function to add a profile
def add_profile(username: str, profile_page: str, profile_photo: bytes) -> None:
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("INSERT INTO profiles VALUES (?, ?, ?)", (username, profile_page, profile_photo))
    conn.commit()
    conn.close()

# Function to get a profile page
def get_profile_page(username: str) -> Optional[str]:
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_page FROM profiles WHERE username=?", (username,))
    profile_page = c.fetchone()
    conn.close()
    if profile_page:
        return profile_page[0]
    return None

# Function to get a profile photo
def get_profile_photo(username: str) -> Optional[bytes]:
    conn = sqlite3.connect('db.sqlite3')
    c = conn.cursor()
    c.execute("SELECT profile_photo FROM profiles WHERE username=?", (username,))
    profile_photo = c.fetchone()
    conn.close()
    if profile_photo:
        return profile_photo[0]
    return None

@app.post("/add_profile")
async def create_profile(username: str = Form(...), profile_page: str = Form(...), profile_photo: UploadFile = File(...)):
    if profile_exists(username):
        raise HTTPException(status_code=403, detail="Profile already exists, creation forbidden")
    if not profile_photo.filename.endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid profile photo format. Only PNG is allowed.")
    add_profile(username, profile_page, await profile_photo.read())
    return {"message": "Profile created successfully"}, 201

@app.get("/profile/{username}")
async def read_profile(username: str):
    profile_page = get_profile_page(username)
    if profile_page is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return HTMLResponse(content=profile_page, media_type="text/html")

@app.get("/profile-photo/{username}")
async def read_profile_photo(username: str):
    profile_photo = get_profile_photo(username)
    if profile_photo is None:
        raise HTTPException(status_code=404, detail="Profile photo not found")
    return profile_photo

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)