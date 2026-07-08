import os
import mimetypes
from typing import Dict
from fastapi import FastAPI, File, UploadFile, HTTPException, Path, Response
from starlette.responses import StreamingResponse

app = FastAPI(title="Image Upload and Share API", description="An API for uploading images and generating shareable links.", version="1.0.0")

# In-memory storage for uploaded files and their metadata
# In production, use a persistent storage solution
storage: Dict[str, bytes] = {}
metadata: Dict[str, str] = {}  # image_id -> content_type

@app.post("/upload", response_model=dict)
async def upload_image(file: UploadFile = File(...)):
    try:
        # Read the file content
        content = await file.read()
        
        # Generate a unique ID for the image
        image_id = str(len(storage) + 1)
        
        # Store the file content
        storage[image_id] = content
        
        # Determine content type
        content_type = file.content_type
        if not content_type:
            # If content type is not provided, guess from filename
            guessed_type, _ = mimetypes.guess_type(file.filename)
            content_type = guessed_type or "application/octet-stream"
        
        # Store the content type
        metadata[image_id] = content_type
        
        return {"id": image_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/images/{imageId}")
async def get_image(imageId: str = Path(..., description="The ID of the image to be viewed.")):
    try:
        # Check if image exists
        if imageId not in storage:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Get the stored content and content type
        content = storage[imageId]
        content_type = metadata[imageId]
        
        # Return the image with the original content type
        return Response(content=content, media_type=content_type)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)