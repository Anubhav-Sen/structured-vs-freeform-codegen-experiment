from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.requests import Request
from typing import Optional
import mimetypes
import uuid
import os

app = FastAPI()

# Store uploaded files in memory for simplicity
# In a real application, consider using a database or file system
uploaded_files = {}

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    content_type = file.content_type
    if not content_type:
        content_type, _ = mimetypes.guess_type(file.filename)
    if not content_type:
        raise HTTPException(status_code=400, detail="Could not determine content type")
    
    file_id = str(uuid.uuid4())
    uploaded_files[file_id] = {
        "content_type": content_type,
        "file": await file.read()
    }
    
    return {"id": file_id}

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    if image_id not in uploaded_files:
        raise HTTPException(status_code=404, detail="Image not found")
    
    file = uploaded_files[image_id]
    return Response(content=file["file"], media_type=file["content_type"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)