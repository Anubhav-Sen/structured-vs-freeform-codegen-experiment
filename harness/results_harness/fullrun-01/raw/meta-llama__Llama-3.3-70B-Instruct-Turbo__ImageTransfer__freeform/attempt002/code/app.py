from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from fastapi.requests import Request
from typing import Optional
import uuid
import os
from PIL import Image
from io import BytesIO

app = FastAPI()

# Create a directory to store the uploaded images
image_dir = "images"
if not os.path.exists(image_dir):
    os.makedirs(image_dir)

# Dictionary to store the uploaded images
images = {}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        # Generate a unique id for the image
        image_id = str(uuid.uuid4())
        
        # Save the image to the directory
        image_path = os.path.join(image_dir, image_id)
        with open(image_path, "wb") as f:
            f.write(await file.read())
        
        # Store the image in the dictionary
        images[image_id] = image_path
        
        # Return the image id
        return {"id": image_id}
    except Exception as e:
        # Return an error message if an internal server error occurs
        return {"error": str(e)}, 500

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Check if the image exists
        if image_id not in images:
            # Return a 404 error if the image is not found
            return {"error": "Image not found"}, 404
        
        # Open the image file
        image_path = images[image_id]
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        # Get the mimetype of the image
        image = Image.open(BytesIO(image_data))
        mimetype = image.get_format_mimetype()
        
        # Return the image as binary data
        return Response(content=image_data, media_type=mimetype)
    except Exception as e:
        # Return an error message if an internal server error occurs
        return {"error": str(e)}, 500

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)