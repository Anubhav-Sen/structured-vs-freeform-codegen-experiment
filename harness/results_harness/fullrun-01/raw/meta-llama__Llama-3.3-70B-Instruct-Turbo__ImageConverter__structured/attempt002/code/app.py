from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os
import tempfile
import shutil

app = FastAPI()

class GIFRequest(BaseModel):
    images: list[bytes]
    targetSize: str
    delay: int = 10
    appendReverted: bool = False

@app.post("/create-gif")
async def create_gif(
    images: list[UploadFile] = File(...),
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
            delay_in_hundredths = int(delay / 10)
            command = [
                "convert",
                "-delay",
                str(delay_in_hundredths),
                "-resize",
                targetSize,
                *image_paths,
            ]
            if appendReverted:
                command.extend(["-reverse", *image_paths[::-1]])
            command.append(gif_path)
            subprocess.run(command, check=True)

            # Return the GIF
            with open(gif_path, "rb") as f:
                return Response(content=f.read(), media_type="image/gif")

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)