from fastapi import FastAPI, File, UploadFile, HTTPException, status
from fastapi.responses import Response
from typing import Dict
import os
import uuid

app = FastAPI()

# In-memory storage for image metadata (in production, use a database)
images_db: Dict[str, Dict[str, str]] = {}
# Directory to store uploaded files
UPLOAD_DIR = "uploaded_images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "No filename provided"}
            )
        
        # Generate a unique ID for the image
        image_id = str(uuid.uuid4())
        
        # Store file with the generated ID
        file_path = os.path.join(UPLOAD_DIR, image_id)
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Store metadata: content type and file path
        images_db[image_id] = {
            "content_type": file.content_type,
            "file_path": file_path
        }
        
        return {"id": image_id}
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(e)}
        )

@app.get("/images/{image_id}")
async def get_image(image_id: str):
    try:
        # Check if image exists in metadata
        if image_id not in images_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "Image not found"}
            )
        
        metadata = images_db[image_id]
        file_path = metadata["file_path"]
        content_type = metadata["content_type"]
        
        # Check if file exists on disk
        if not os.path.exists(file_path):
            # If file is missing, clean up metadata
            del images_db[image_id]
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "Image not found"}
            )
        
        # Read file content
        with open(file_path, "rb") as f:
            content = f.read()
        
        # Return image with original content type, inline display
        return Response(
            content=content,
            media_type=content_type,
            headers={"Content-Disposition": "inline"}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": str(e)}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)