from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.requests import Request
from pydantic import BaseModel
from typing import Optional
import uuid
import os
from starlette.responses import FileResponse

app = FastAPI()

# Create a directory to store the uploaded images
image_dir = "images"
if not os.path.exists(image_dir):
    os.makedirs(image_dir)

class Image(BaseModel):
    id: str
    file: str

# Store the uploaded images in memory for simplicity
# In a real-world application, you would use a database
images = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    # Generate a unique ID for the image
    image_id = str(uuid.uuid4())
    
    # Save the image to the directory
    image_path = os.path.join(image_dir, image_id)
    with open(image_path, "wb") as f:
        f.write(await file.read())
    
    # Store the image in memory
    images[image_id] = image_path
    
    # Return the ID of the uploaded image
    return {"id": image_id}

@app.get("/images/{imageId}")
async def get_image(imageId: str):
    # Check if the image exists
    if imageId not in images:
        raise HTTPException(status_code=404, detail="Image not found")
    
    # Get the image path
    image_path = images[imageId]
    
    # Return the image as a response
    return FileResponse(image_path, media_type="image/*")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)