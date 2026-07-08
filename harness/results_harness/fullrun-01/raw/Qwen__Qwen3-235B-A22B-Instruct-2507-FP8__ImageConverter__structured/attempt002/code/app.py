from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from typing import List
import tempfile
import os
import subprocess
import shutil

app = FastAPI(title="GIF Creator API", description="API to create a GIF from a set of images with specified parameters.", version="1.0.0")

@app.post("/create-gif", summary="Create a GIF from images", description="Accepts images, a target size, delay, and a flag to append a reverted version to create a GIF.")
async def create_gif(
    images: List[UploadFile] = File(..., description="Array of images to be included in the GIF."),
    targetSize: str = Form(..., description="Target size for the GIF in pixels (width x height).", example="500x500"),
    delay: int = Form(10, description="Delay between frames in milliseconds.", example=100),
    appendReverted: bool = Form(False, description="Whether to append a reverted version of the images to the GIF.", example=True)
):
    # Validate targetSize format
    if 'x' not in targetSize:
        raise HTTPException(status_code=400, detail="targetSize must be in the format 'widthxheight' (e.g., 500x500).")
    
    try:
        width, height = targetSize.lower().split('x')
        width = int(width)
        height = int(height)
        if width <= 0 or height <= 0:
            raise ValueError
    except ValueError:
        raise HTTPException(status_code=400, detail="targetSize must be two positive integers separated by 'x'.")

    if delay < 0:
        raise HTTPException(status_code=400, detail="Delay must be a non-negative integer.")

    # Create a temporary directory to store uploaded images
    with tempfile.TemporaryDirectory() as temp_dir:
        input_files = []
        output_files = []

        try:
            # Save uploaded images to the temporary directory
            for i, image in enumerate(images):
                input_path = os.path.join(temp_dir, f"input_{i}.png")
                with open(input_path, "wb") as buffer:
                    shutil.copyfileobj(image.file, buffer)
                input_files.append(input_path)

                # Resize image using ImageMagick convert
                output_path = os.path.join(temp_dir, f"resized_{i}.png")
                subprocess.run([
                    "convert", input_path,
                    "-resize", f"{width}x{height}^",
                    "-gravity", "center",
                    "-extent", f"{width}x{height}",
                    output_path
                ], check=True)
                output_files.append(output_path)

            # Prepare the convert command for creating the GIF
            gif_path = os.path.join(temp_dir, "output.gif")
            cmd = ["convert", "-delay", str(delay // 10), "-loop", "0"]  # delay in hundredths of a second

            # Add all resized images
            cmd.extend(output_files)

            # If appendReverted is True, append the images in reverse order (excluding the last one to avoid duplication at turnaround)
            if appendReverted:
                cmd.extend(reversed(output_files))

            cmd.append(gif_path)

            # Run the command
            subprocess.run(cmd, check=True)

            # Read the generated GIF
            with open(gif_path, "rb") as f:
                gif_data = f.read()

            return Response(content=gif_data, media_type="image/gif")

        except subprocess.CalledProcessError as e:
            raise HTTPException(status_code=500, detail=f"Image processing failed: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)