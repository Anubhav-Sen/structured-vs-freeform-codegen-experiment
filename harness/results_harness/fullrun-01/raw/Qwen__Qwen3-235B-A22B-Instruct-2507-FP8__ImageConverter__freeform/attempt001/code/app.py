from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
import tempfile
import os
import subprocess
import shutil

app = FastAPI()

@app.post("/create-gif")
async def create_gif(
    images: list[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    # Validate targetSize format
    if not isinstance(targetSize, str) or 'x' not in targetSize:
        raise HTTPException(status_code=400, detail="targetSize must be a string in format 'widthxheight' like '500x500'")
    
    try:
        width, height = targetSize.lower().split('x')
        width = int(width)
        height = int(height)
        if width <= 0 or height <= 0:
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=400, detail="targetSize must be in format 'widthxheight' with positive integers")

    if delay < 0:
        raise HTTPException(status_code=400, detail="delay must be a non-negative integer")

    if not images:
        raise HTTPException(status_code=400, detail="At least one image is required")

    # Create temporary directory to store uploaded images and output gif
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            image_paths = []
            output_gif_path = os.path.join(temp_dir, "output.gif")
            
            # Save uploaded images to temporary directory
            for i, image in enumerate(images):
                # Validate image content
                if not image.content_type or not image.content_type.startswith("image/"):
                    raise HTTPException(status_code=400, detail=f"File {i+1} is not a valid image")
                
                temp_image_path = os.path.join(temp_dir, f"image_{i:03d}{os.path.splitext(image.filename)[1] if image.filename else '.png'}")
                with open(temp_image_path, "wb") as buffer:
                    shutil.copyfileobj(image.file, buffer)
                image_paths.append(temp_image_path)
            
            # Create a list of all image paths for the GIF
            all_image_paths = image_paths.copy()
            
            # If appendReverted is True, append the reversed list of images
            if appendReverted:
                all_image_paths.extend(reversed(image_paths))
            
            # Use ImageMagick's convert command to create the GIF
            # Resize all images to target size, set delay between frames, and create GIF
            convert_command = [
                "convert",
                "-resize", f"{width}x{height}!",
                "-delay", str(delay),
                *all_image_paths,
                output_gif_path
            ]
            
            result = subprocess.run(convert_command, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail=f"Image conversion failed: {result.stderr}")
            
            # Read the generated GIF file
            with open(output_gif_path, "rb") as gif_file:
                gif_content = gif_file.read()
            
            # Return the GIF as binary response
            return Response(content=gif_content, media_type="image/gif")
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)