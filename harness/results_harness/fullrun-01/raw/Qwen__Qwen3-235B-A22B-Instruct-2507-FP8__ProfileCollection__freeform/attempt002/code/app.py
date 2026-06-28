import os
import sqlite3
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
import uvicorn

app = FastAPI()

# Database initialization
DB_PATH = "db.sqlite3"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                username TEXT PRIMARY KEY,
                profile_page BLOB NOT NULL,
                profile_photo BLOB NOT NULL
            )
        """)
        conn.commit()

@app.on_event("startup")
def on_startup():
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

    # Prevent empty content
    if not page_content:
        raise HTTPException(status_code=400, detail="Profile page content is required")
    if not photo_content:
        raise HTTPException(status_code=400, detail="Profile photo is required")

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM profiles WHERE username = ?", (username,))
        if cursor.fetchone():
            raise HTTPException(status_code=403, detail="Profile already exists, creation forbidden")

        cursor.execute(
            "INSERT INTO profiles (username, profile_page, profile_photo) VALUES (?, ?, ?)",
            (username, page_content, photo_content)
        )
        conn.commit()

    return Response(status_code=201)

@app.get("/profile/{username}")
async def get_profile(username: str):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT profile_page FROM profiles WHERE username = ?", (username,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Profile not found")
        return Response(content=row[0], media_type="text/html")

@app.get("/profile-photo/{username}")
async def get_profile_photo(username: str):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT profile_photo FROM profiles WHERE username = ?", (username,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Profile photo not found")
        return Response(content=row[0], media_type="image/png")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)