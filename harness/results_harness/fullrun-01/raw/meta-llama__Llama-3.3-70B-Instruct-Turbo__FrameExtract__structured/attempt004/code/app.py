from fastapi import FastAPI, File, UploadFile, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os

app = FastAPI()

class FrameExtractRequest(BaseModel):
    videoFileName: str
    frameNumber: int
    video: bytes

@app.post("/extract")
async def extract_frame(videoFileName: str = File(...), frameNumber: int = File(...), video: UploadFile = File(...)):
    # Save the uploaded video to a temporary file
    with open("temp.mp4", "wb") as f:
        f.write(await video.read())

    # Use ffmpeg to extract the frame
    command = f"ffmpeg -i temp.mp4 -vf select='eq(n\\,{frameNumber})' -vframes 1 output.png"
    try:
        subprocess.check_output(command, shell=True)
    except subprocess.CalledProcessError:
        # If the frame is not found, return 404
        return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

    # Read the extracted frame
    with open("output.png", "rb") as f:
        frame = f.read()

    # Remove the temporary files
    os.remove("temp.mp4")
    os.remove("output.png")

    # Return the extracted frame
    return Response(content=frame, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)