from fastapi import FastAPI, File, UploadFile, HTTPException, Path
from fastapi.responses import Response
import os
import uuid

app = FastAPI(title="Image Upload and Share API", description="An API for uploading images and generating shareable links.", version="1.0.0")

# In-memory storage for image data and metadata (in production, use a persistent storage)
images_db = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Read file content
        content = await file.read()
        
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        
        # Store the image data, filename, and content type
        images_db[image_id] = {
            "content": content,
            "content_type": file.content_type,
        }
        
        # Return the image ID as JSON
        return {"id": image_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/images/{imageId}")
async def get_image(imageId: str = Path(..., description="The ID of the image to be viewed.")):
    try:
        # Retrieve image from storage
        image_data = images_db.get(imageId)
        if not image_data:
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Serve the image with the original content type
        return Response(
            content=image_data["content"],
            media_type=image_data["content_type"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)