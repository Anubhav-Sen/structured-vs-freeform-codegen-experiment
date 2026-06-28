from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from typing import Dict
import uuid
import os

app = FastAPI()

# In-memory storage for simplicity
# In a real application, consider using a database or file system
image_storage: Dict[str, Dict] = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        
        # Store the image and its metadata
        image_storage[image_id] = {
            "bytes": await file.read(),
            "content_type": file.content_type
        }
        
        # Return the image ID
        return {"id": image_id}
    except Exception as e:
        # Handle internal server errors
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Retrieve the image from storage
        image = image_storage.get(image_id)
        
        if image is None:
            # Handle image not found
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Return the image as a response
        return Response(content=image["bytes"], media_type=image["content_type"], headers={"Content-Disposition": "inline"})
    except Exception as e:
        # Handle internal server errors
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)