from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import Response
from typing import List
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/create-gif")
async def create_gif(
    images: List[UploadFile] = File(...),
    targetSize: str = Form(...),
    delay: int = Form(10),
    appendReverted: bool = Form(False)
):
    try:
        # Create a temporary directory to store the images
        with tempfile.TemporaryDirectory() as tmp_dir:
            # Save the images to the temporary directory
            image_paths = []
            for i, image in enumerate(images):
                image_path = os.path.join(tmp_dir, f"image_{i}.jpg")
                with open(image_path, "wb") as f:
                    f.write(await image.read())
                image_paths.append(image_path)

            # Create the GIF
            gif_path = os.path.join(tmp_dir, "output.gif")
            width, height = map(int, targetSize.split("x"))
            command = [
                "convert",
                "-resize",
                f"{width}x{height}",
                "-delay",
                str(delay),
                "-loop",
                "0",
                *image_paths,
                gif_path
            ]
            if appendReverted:
                reversed_image_paths = image_paths[::-1]
                command.extend(reversed_image_paths)
            subprocess.run(command, check=True)

            # Return the GIF
            with open(gif_path, "rb") as f:
                return Response(content=f.read(), media_type="image/gif")
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="Failed to create GIF")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)