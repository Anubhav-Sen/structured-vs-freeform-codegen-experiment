from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os
import uuid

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
        temp_dir = str(uuid.uuid4())
        os.mkdir(temp_dir)

        # Save the images to the temporary directory
        image_paths = []
        for i, image in enumerate(images):
            image_path = os.path.join(temp_dir, f"image_{i}.jpg")
            with open(image_path, "wb") as f:
                f.write(await image.read())
            image_paths.append(image_path)

        # Create the GIF
        gif_path = os.path.join(temp_dir, "gif.gif")
        command = f"convert -delay {delay} -resize {targetSize} {' '.join(image_paths)} {gif_path}"
        if appendReverted:
            command += f" -reverse {' '.join(image_paths)}"

        subprocess.run(command, shell=True, check=True)

        # Return the GIF
        with open(gif_path, "rb") as f:
            gif_data = f.read()

        # Clean up
        for file in os.listdir(temp_dir):
            os.remove(os.path.join(temp_dir, file))
        os.rmdir(temp_dir)

        return Response(content=gif_data, media_type="image/gif")

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)