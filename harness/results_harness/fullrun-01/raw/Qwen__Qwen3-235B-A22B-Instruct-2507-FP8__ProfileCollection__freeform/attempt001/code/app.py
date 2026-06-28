import sqlite3
import os
from fastapi import FastAPI, Form, File, UploadFile, HTTPException, Path, Response
from fastapi.responses import HTMLResponse
from typing import Optional

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS profiles (
            username TEXT PRIMARY KEY,
            profile_page BLOB NOT NULL,
            profile_photo BLOB NOT NULL
        )
    """)
    conn.commit()
    conn.close()

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/add_profile")
async def add_profile(
    username: str = Form(...),
    profile_page: UploadFile = File(...),
    profile_photo: UploadFile = File(...)
):
    # Validate file types
    if profile_page.content_type != "text/html":
        raise HTTPException(status_code=400, detail="Profile page must be HTML content")
    if profile_photo.content_type != "image/png":
        raise HTTPException(status_code=400, detail="Profile photo must be a PNG image")
    
    # Read file contents
    page_content = await profile_page.read()
    photo_content = await profile_photo.read()
    
    # Check if files are empty
    if not page_content:
        raise HTTPException(status_code=400, detail="Profile page content cannot be empty")
    if not photo_content:
        raise HTTPException(status_code=400, detail="Profile photo cannot be empty")
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if username already exists
    cursor.execute("SELECT username FROM profiles WHERE username = ?", (username,))
    if cursor.fetchone() is not None:
        conn.close()
        raise HTTPException(status_code=403, detail="Profile already exists, creation forbidden")
    
    # Insert new profile
    try:
        cursor.execute(
            "INSERT INTO profiles (username, profile_page, profile_photo) VALUES (?, ?, ?)",
            (username, page_content, photo_content)
        )
        conn.commit()
        conn.close()
        return Response(status_code=201)
    except sqlite3.Error as e:
        conn.close()
        raise HTTPException(status_code=400, detail=f"Database error: {str(e)}")

@app.get("/profile/{username}", response_class=HTMLResponse)
async def get_profile(username: str = Path(..., title="The username of the profile to retrieve")):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT profile_page FROM profiles WHERE username = ?", (username,))
    result = cursor.fetchone()
    conn.close()
    
    if result is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return Response(content=result[0], media_type="text/html")

@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str = Path(..., title="The username of the profile photo to retrieve")):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT profile_photo FROM profiles WHERE username = ?", (username,))
    result = cursor.fetchone()
    conn.close()
    
    if result is None:
        raise HTTPException(status_code=404, detail="Profile photo not found")
    
    return Response(content=result[0], media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)