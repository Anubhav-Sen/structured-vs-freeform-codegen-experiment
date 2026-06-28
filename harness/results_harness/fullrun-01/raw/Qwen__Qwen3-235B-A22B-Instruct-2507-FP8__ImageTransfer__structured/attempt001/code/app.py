from fastapi import FastAPI, File, UploadFile, HTTPException, Path
from fastapi.responses import Response
import os
import uuid

app = FastAPI(title="Image Upload and Share API", description="An API for uploading images and generating shareable links.", version="1.0.0")

# Directory to store uploaded images
UPLOAD_DIRECTORY = "./uploaded_images"
os.makedirs(UPLOAD_DIRECTORY, exist_ok=True)

@app.post("/upload", summary="Upload an image. Accept all formats.", description="Allow users to upload images, returning a shareable link.")
async def upload_image(file: UploadFile = File(...)):
    try:
        if not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Uploaded file is not an image.")
        
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        file_location = os.path.join(UPLOAD_DIRECTORY, f"{image_id}{file_extension}")

        # Save the file
        with open(file_location, "wb") as f:
            content = await file.read()
            f.write(content)

        # Store metadata (filename and content type) for later use
        metadata_file = f"{file_location}.meta"
        with open(metadata_file, "w") as meta:
            meta.write(f"{file.filename}\n{file.content_type}")

        return {"id": image_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/images/{imageId}", summary="Share an image", description="Look at an image in the browser.")
async def get_image(imageId: str = Path(..., description="The ID of the image to be viewed.")):
    try:
        # Find the file by imageId
        files = os.listdir(UPLOAD_DIRECTORY)
        image_file = None
        content_type = "application/octet-stream"
        original_filename = "image"

        for f in files:
            if f.startswith(imageId) and not f.endswith(".meta"):
                image_file = os.path.join(UPLOAD_DIRECTORY, f)
                meta_file = f"{image_file}.meta"
                if os.path.exists(meta_file):
                    with open(meta_file, "r") as meta:
                        lines = meta.readlines()
                        if len(lines) >= 2:
                            original_filename = lines[0].strip()
                            content_type = lines[1].strip()
                break

        if not image_file or not os.path.exists(image_file):
            raise HTTPException(status_code=404, detail="Image not found")

        with open(image_file, "rb") as f:
            image_data = f.read()

        # Return the image with appropriate content type and inline disposition to view in browser
        return Response(content=image_data, media_type=content_type)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)