from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from typing import Optional
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = File(...)):
    # Save the uploaded video to a temporary file
    temp_dir = tempfile.mkdtemp()
    video_path = os.path.join(temp_dir, videoFileName)
    with open(video_path, "wb") as f:
        f.write(await video.read())

    # Extract the frame using ffmpeg
    output_path = os.path.join(temp_dir, "output.png")
    command = f"ffmpeg -i {video_path} -vf 'select=eq(n\\,{frameNumber})' -vframes 1 {output_path} -y"
    subprocess.run(command, shell=True)

    # Check if the output file exists and is not empty
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        return JSONResponse({"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

    # Read the output file and return it as a response
    with open(output_path, "rb") as f:
        output_bytes = f.read()

    # Clean up the temporary files
    import shutil
    shutil.rmtree(temp_dir)

    return Response(content=output_bytes, media_type="image/png", status_code=200)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)