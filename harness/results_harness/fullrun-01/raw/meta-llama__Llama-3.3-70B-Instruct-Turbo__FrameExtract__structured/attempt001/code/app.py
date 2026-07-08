from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os
import uuid

app = FastAPI()

class FrameExtractRequest(BaseModel):
    videoFileName: str
    frameNumber: int
    video: bytes

@app.post("/extract")
async def extract_frame(video: UploadFile = File(...), videoFileName: str = Form(...), frameNumber: int = Form(...)):
    # Save the uploaded video to a temporary file
    temp_video_file = f"{uuid.uuid4()}.mp4"
    with open(temp_video_file, "wb") as f:
        f.write(await video.read())

    # Extract the frame using ffmpeg
    temp_image_file = f"{uuid.uuid4()}.png"
    try:
        subprocess.run(f"ffmpeg -i {temp_video_file} -vf select='eq(pict_type\,PICT_TYPE_I)' -vframes 1 -ss {frameNumber / 30} {temp_image_file}", shell=True, check=True)
    except subprocess.CalledProcessError:
        # If the frame is not found, return a 404 error
        os.remove(temp_video_file)
        return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

    # Read the extracted image and return it as a response
    with open(temp_image_file, "rb") as f:
        image_data = f.read()

    # Remove the temporary files
    os.remove(temp_video_file)
    os.remove(temp_image_file)

    return Response(content=image_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)