from fastapi import FastAPI, File, UploadFile, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os
import tempfile
import shutil

app = FastAPI()

class FrameExtractRequest(BaseModel):
    videoFileName: str
    frameNumber: int
    video: bytes

@app.post("/extract")
async def extract_frame(videoFileName: str, frameNumber: int, video: UploadFile = File(...)):
    # Create a temporary directory to store the video and frame
    temp_dir = tempfile.mkdtemp()
    try:
        # Save the video to a temporary file
        video_path = os.path.join(temp_dir, videoFileName)
        with open(video_path, "wb") as f:
            f.write(await video.read())

        # Extract the frame using ffmpeg
        frame_path = os.path.join(temp_dir, "frame.png")
        command = f"ffmpeg -i {video_path} -vf 'select=eq(n\\,{frameNumber})' -vframes 1 {frame_path} -y"
        subprocess.run(command, shell=True, check=True)

        # Check if the frame was extracted successfully
        if not os.path.exists(frame_path) or os.path.getsize(frame_path) == 0:
            return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

        # Return the extracted frame as PNG bytes
        with open(frame_path, "rb") as f:
            return Response(content=f.read(), media_type="image/png")
    finally:
        # Clean up the temporary directory
        shutil.rmtree(temp_dir)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)