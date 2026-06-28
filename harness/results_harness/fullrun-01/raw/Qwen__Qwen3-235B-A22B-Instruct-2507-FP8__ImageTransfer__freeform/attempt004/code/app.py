import os
import uuid
import mimetypes
from typing import Dict
from fastapi import FastAPI, File, UploadFile, HTTPException, Response
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

app = FastAPI()

# In-memory storage for image metadata (in production, use a database)
images_db: Dict[str, Dict[str, str]] = {}

# Directory to store uploaded images
UPLOAD_DIR = "uploaded_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Add CORS middleware if needed (optional, for broader access)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        if not file.filename:
            return JSONResponse(
                status_code=400,
                content={"error": "No filename provided"},
            )

        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())

        # Read file content
        content = await file.read()

        # Determine content type
        content_type = file.content_type
        if not content_type or content_type == "application/octet-stream":
            # Fallback to guessing from filename
            guessed_type, _ = mimetypes.guess_type(file.filename)
            if guessed_type:
                content_type = guessed_type

        # Default to application/octet-stream if still unknown
        if not content_type:
            content_type = "application/octet-stream"

        # Save file to disk
        file_path = os.path.join(UPLOAD_DIR, image_id)
        with open(file_path, "wb") as f:
            f.write(content)

        # Store metadata
        images_db[image_id] = {
            "filename": file.filename,
            "content_type": content_type,
            "file_path": file_path,
        }

        return {"id": image_id}

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e)},
        )

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Check if image exists in metadata
        if image_id not in images_db:
            return JSONResponse(
                status_code=404,
                content={"error": "Image not found"},
            )

        image_data = images_db[image_id]
        file_path = image_data["file_path"]
        content_type = image_data["content_type"]

        # Check if file exists on disk
        if not os.path.exists(file_path):
            # Clean up metadata if file is missing
            del images_db[image_id]
            return JSONResponse(
                status_code=404,
                content={"error": "Image not found"},
            )

        # Read file as bytes
        with open(file_path, "rb") as f:
            content = f.read()

        # Return image with original content type, inline display
        return Response(content=content, media_type=content_type)

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": str(e)},
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)