import os
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class FrameExtractRequest(BaseModel):
    videoFileName: str
    frameNumber: int
    video: bytes

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = File(...)):
    # Save the uploaded video to a temporary file
    with open("temp.mp4", "wb") as f:
        f.write(await video.read())

    # Use ffmpeg to extract the frame at the specified index
    try:
        subprocess.run(["ffmpeg", "-i", "temp.mp4", "-vf", f"select='eq(pict_type\,PICT_TYPE_I)'", "-vframes", "1", f"-ss", f"{frameNumber/30:.2f}", "output.png"], check=True)
    except subprocess.CalledProcessError:
        # If the frame is not found, return a 404 error
        return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

    # Return the extracted frame as a PNG image
    with open("output.png", "rb") as f:
        image_data = f.read()
    os.remove("temp.mp4")
    os.remove("output.png")
    return Response(content=image_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)