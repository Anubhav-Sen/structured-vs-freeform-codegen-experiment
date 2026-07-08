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
            raise ValueError()
    except ValueError:
        raise HTTPException(status_code=400, detail="targetSize must be in format 'widthxheight' with positive integers")

    if delay < 0:
        raise HTTPException(status_code=400, detail="delay must be a non-negative integer")

    if not images:
        raise HTTPException(status_code=400, detail="At least one image is required")

    # Create temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            image_paths = []
            output_gif_path = os.path.join(temp_dir, "output.gif")

            # Save uploaded images to temp directory
            for i, img in enumerate(images):
                ext = os.path.splitext(img.filename)[1].lower()
                if not ext:
                    ext = '.png'  # default extension
                input_path = os.path.join(temp_dir, f"input_{i:03d}{ext}")
                with open(input_path, "wb") as f:
                    f.write(await img.read())
                image_paths.append(input_path)

            # Prepare the convert command
            cmd = [
                "convert",
                "-resize", f"{width}x{height}!",
                "-delay", str(delay // 10),  # Convert ms to GIF's centiseconds
            ]

            # Add all forward images
            cmd.extend(image_paths)

            # Add reversed images if requested
            if appendReverted:
                cmd.extend(reversed(image_paths))

            # Set output format and path
            cmd.extend(["GIF:-"])  # Output as GIF to stdout

            # Run the command
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            if result.returncode != 0:
                raise HTTPException(
                    status_code=500,
                    detail=f"Image conversion failed: {result.stderr.decode()}"
                )

            # Return the GIF as binary response
            return Response(
                content=result.stdout,
                media_type="image/gif",
                headers={
                    "Content-Disposition": "inline; filename=output.gif"
                }
            )

        except subprocess.SubprocessError as e:
            raise HTTPException(status_code=500, detail=f"Subprocess error: {str(e)}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)