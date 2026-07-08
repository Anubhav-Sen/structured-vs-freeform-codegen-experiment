from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.requests import Request
from typing import Optional
import mimetypes
import uuid
import os

app = FastAPI()

# Store uploaded images in memory for simplicity
# In a real application, consider using a database or file system
images = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Get the content type from the uploaded file
        content_type = file.content_type
        if not content_type:
            # If content type is not provided, guess it from the filename
            content_type, _ = mimetypes.guess_type(file.filename)
            if not content_type:
                # If still not found, raise an error
                raise HTTPException(status_code=400, detail="Invalid file type")

        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())

        # Store the image in memory
        images[image_id] = {
            "content_type": content_type,
            "bytes": await file.read()
        }

        # Return the image ID
        return {"id": image_id}

    except Exception as e:
        # Handle internal server errors
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Get the image from memory
        image = images.get(image_id)
        if not image:
            # If image is not found, raise a 404 error
            raise HTTPException(status_code=404, detail="Image not found")

        # Return the image as a response
        return Response(content=image["bytes"], media_type=image["content_type"])

    except Exception as e:
        # Handle internal server errors
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)