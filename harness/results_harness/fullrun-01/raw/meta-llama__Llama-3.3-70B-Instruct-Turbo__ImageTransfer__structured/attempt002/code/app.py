from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from typing import Optional
import uvicorn
import os
import uuid

app = FastAPI()

# Store uploaded images in memory for simplicity
# In a real application, consider using a database or file system
uploaded_images = {}

class Image(BaseModel):
    id: str
    content_type: str
    data: bytes

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    if not file:
        raise HTTPException(status_code=400, detail="No file provided")
    
    image_id = str(uuid.uuid4())
    content_type = file.content_type
    data = await file.read()
    
    uploaded_images[image_id] = Image(id=image_id, content_type=content_type, data=data)
    
    return {"id": image_id}

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    if imageId not in uploaded_images:
        raise HTTPException(status_code=404, detail="Image not found")
    
    image = uploaded_images[imageId]
    return Response(content=image.data, media_type=image.content_type)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)