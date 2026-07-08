from fastapi import FastAPI, File, UploadFile, HTTPException, Path
from fastapi.responses import Response
import os
import uuid
from typing import Dict

app = FastAPI()

# Directory to store uploaded images
UPLOAD_DIRECTORY = "./uploaded_images"
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

# In-memory storage for image metadata (could be replaced with a database)
image_metadata: Dict[str, str] = {}  # image_id -> filename
image_content_types: Dict[str, str] = {}  # image_id -> content_type

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        if not file:
            return {"error": "No file provided"}, 400

        # Validate that it's an image
        if not file.content_type.startswith("image/"):
            return {"error": "Uploaded file is not an image"}, 400

        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{image_id}{file_extension}"
        file_location = os.path.join(UPLOAD_DIRECTORY, filename)

        # Save the file
        with open(file_location, "wb") as f:
            f.write(await file.read())

        # Store metadata
        image_metadata[image_id] = filename
        image_content_types[image_id] = file.content_type

        return {"id": image_id}

    except Exception as e:
        return {"error": str(e)}, 500

@app.get("/images/{imageId}")
async def get_image(imageId: str = Path(..., alias="imageId")):
    try:
        if imageId not in image_metadata:
            return {"error": "Image not found"}, 404

        filename = image_metadata[imageId]
        file_location = os.path.join(UPLOAD_DIRECTORY, filename)

        if not os.path.exists(file_location):
            # Clean up metadata if file is missing
            del image_metadata[imageId]
            del image_content_types[imageId]
            return {"error": "Image not found"}, 404

        # Read the file as binary
        with open(file_location, "rb") as f:
            image_data = f.read()

        # Get the original content type
        content_type = image_content_types[imageId]

        # Return the image with the correct MIME type
        return Response(content=image_data, media_type=content_type)

    except Exception as e:
        return {"error": str(e)}, 500

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)