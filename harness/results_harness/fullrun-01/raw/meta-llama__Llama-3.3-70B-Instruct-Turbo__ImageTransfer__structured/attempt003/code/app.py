from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional
import uuid
import os

app = FastAPI()

# Store uploaded files in memory for simplicity
# In a real application, consider using a database or file system
uploaded_files = {}

class UploadResponse(BaseModel):
    id: str

@app.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    uploaded_files[file_id] = (file.file.read(), file.filename, file.content_type)
    return UploadResponse(id=file_id)

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    if imageId not in uploaded_files:
        raise HTTPException(status_code=404, detail="Image not found")
    file_bytes, filename, content_type = uploaded_files[imageId]
    return Response(content=file_bytes, media_type=content_type)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)