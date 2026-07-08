from fastapi import FastAPI, File, UploadFile, HTTPException, Path, status
from fastapi.responses import Response
from typing import Dict
import uuid
import os

app = FastAPI(title="Image Upload and Share API", version="1.0.0")

# In-memory storage for image data and metadata (in production, use a persistent storage)
images: Dict[str, Dict[str, bytes]] = {}
image_content_types: Dict[str, str] = {}

@app.post("/upload", status_code=status.HTTP_200_OK)
async def upload_image(file: UploadFile = File(...)):
    if not file:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Validate that it's an image (basic check on content type)
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file is not an image")
    
    # Generate a unique ID for the image
    image_id = str(uuid.uuid4())
    
    try:
        # Read the file content
        content = await file.read()
        
        # Store the image content and its content type
        images[image_id] = content
        image_content_types[image_id] = file.content_type
        
        return {"id": image_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/images/{imageId}")
async def get_image(imageId: str = Path(..., description="The ID of the image to be viewed.")):
    # Check if the image exists
    if imageId not in images:
        raise HTTPException(status_code=404, detail="Image not found")
    
    try:
        # Retrieve the image content and content type
        content = images[imageId]
        content_type = image_content_types[imageId]
        
        # Return the image with the original content type
        return Response(content=content, media_type=content_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)