from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import Response
import os
import uuid
from typing import Dict

app = FastAPI()

# Directory to store uploaded images
UPLOAD_DIRECTORY = "uploaded_images"

# Create the upload directory if it doesn't exist
if not os.path.exists(UPLOAD_DIRECTORY):
    os.makedirs(UPLOAD_DIRECTORY)

# In-memory storage for image metadata (could be replaced with a database)
images_db: Dict[str, str] = {}  # Maps image ID to file path

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        if not file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "No file provided"}
            )

        # Validate that it's an image file by checking content type
        if not file.content_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "Uploaded file is not an image"}
            )

        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())

        # Create file path
        file_extension = os.path.splitext(file.filename)[1]
        file_path = os.path.join(UPLOAD_DIRECTORY, f"{image_id}{file_extension}")

        # Save the file
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Store image metadata
        images_db[image_id] = file_path

        return {"id": image_id}

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Internal server error"}
        )

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Check if image exists in our database
        if image_id not in images_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "Image not found"}
            )

        file_path = images_db[image_id]

        if not os.path.exists(file_path):
            # If file doesn't exist on disk, remove from db and return 404
            del images_db[image_id]
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "Image not found"}
            )

        # Read the file content
        with open(file_path, "rb") as f:
            content = f.read()

        # Get the content type from the file
        content_type = "image/" + os.path.splitext(file_path)[1][1:]  # Remove the dot

        # If we couldn't determine the type, default to jpeg
        if content_type == "image/":
            content_type = "image/jpeg"

        # Return the image with appropriate content type
        return Response(content=content, media_type=content_type)

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Internal server error"}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)