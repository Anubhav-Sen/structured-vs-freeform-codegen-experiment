import os
import tempfile
import subprocess
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI()

class FrameExtractRequest(BaseModel):
    videoFileName: str
    frameNumber: int
    video: bytes

@app.post("/extract")
async def extract_frame(videoFileName: str, frameNumber: int, video: UploadFile = File(...)):
    # Create a temporary directory to store the video and frame
    with tempfile.TemporaryDirectory() as tmp_dir:
        # Save the uploaded video to a temporary file
        video_path = os.path.join(tmp_dir, videoFileName)
        with open(video_path, "wb") as f:
            f.write(await video.read())

        # Create a temporary file to store the extracted frame
        frame_path = os.path.join(tmp_dir, "frame.png")

        # Use ffmpeg to extract the frame
        command = f"ffmpeg -i {video_path} -vf 'select=eq(n\\,{frameNumber})' -vframes 1 {frame_path} -y"
        subprocess.run(command, shell=True, check=True)

        # Check if the frame was extracted successfully
        if not os.path.exists(frame_path) or os.path.getsize(frame_path) == 0:
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

        # Return the extracted frame as PNG bytes
        with open(frame_path, "rb") as f:
            return Response(content=f.read(), media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)