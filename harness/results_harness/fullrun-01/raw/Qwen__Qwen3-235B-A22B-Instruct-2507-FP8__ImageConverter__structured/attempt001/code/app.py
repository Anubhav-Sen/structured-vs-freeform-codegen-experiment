from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
import tempfile
import os
import subprocess
import shlex

app = FastAPI(title="GIF Creator API", description="API to create a GIF from a set of images with specified parameters.", version="1.0.0")

@app.post("/create-gif", summary="Create a GIF from images", description="Accepts images, a target size, delay, and a flag to append a reverted version to create a GIF.")
async def create_gif(
    images: list[UploadFile] = File(..., description="Array of images to be included in the GIF."),
    targetSize: str = Form(..., description="Target size for the GIF in pixels (width x height).", example="500x500"),
    delay: int = Form(10, description="Delay between frames in milliseconds.", example=100),
    appendReverted: bool = Form(False, description="Whether to append a reverted version of the images to the GIF.", example=True)
):
    # Validate targetSize format
    if not targetSize or 'x' not in targetSize:
        raise HTTPException(status_code=400, detail="targetSize must be in format WxH (e.g., 500x500)")
    
    try:
        width, height = targetSize.lower().split('x')
        width = int(width)
        height = int(height)
        if width <= 0 or height <= 0:
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=400, detail="targetSize must be two positive integers separated by 'x'")

    if delay < 1:
        raise HTTPException(status_code=400, detail="delay must be a positive integer")

    if len(images) == 0:
        raise HTTPException(status_code=400, detail="At least one image is required")

    # Create temporary directory to store uploaded images and output GIF
    with tempfile.TemporaryDirectory() as temp_dir:
        input_files = []
        output_gif = os.path.join(temp_dir, "output.gif")

        # Save uploaded images to temporary directory
        for i, image in enumerate(images):
            input_path = os.path.join(temp_dir, f"image_{i}.png")
            with open(input_path, "wb") as f:
                f.write(await image.read())
            input_files.append(input_path)

        # Build ImageMagick convert command
        # Resize all images to target size
        cmd = ["convert", "-resize", f"{width}x{height}!"]
        
        # Add input files
        cmd.extend(input_files)
        
        # Add delay between frames
        cmd.extend(["-delay", str(delay)])
        
        # If appendReverted is True, append the reversed sequence
        if appendReverted:
            cmd.extend(list(reversed(input_files)))
        
        # Set output file
        cmd.append(output_gif)

        try:
            # Execute the command
            result = subprocess.run(cmd, capture_output=True)
            if result.returncode != 0:
                error_msg = result.stderr.decode('utf-8') if result.stderr else "Unknown error"
                raise HTTPException(status_code=500, detail=f"Image conversion failed: {error_msg}")
            
            # Read the generated GIF
            with open(output_gif, "rb") as f:
                gif_content = f.read()
            
            return Response(content=gif_content, media_type="image/gif")
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create GIF: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)