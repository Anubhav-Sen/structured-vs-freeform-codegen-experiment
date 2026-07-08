from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
import subprocess
import os

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = File(...)):
    # Save the uploaded video to a temporary file
    with open("temp.mp4", "wb") as f:
        f.write(video.file.read())

    # Use ffmpeg to extract the specified frame
    try:
        # Extract the frame using ffmpeg
        output = subprocess.check_output([
            "ffmpeg",
            "-i", "temp.mp4",
            "-vf", f"select='eq(n\,{frameNumber})'",
            "-vframes", "1",
            "-f", "image2",
            "temp.png"
        ])

        # Return the extracted frame as PNG bytes
        with open("temp.png", "rb") as f:
            png_bytes = f.read()
        os.remove("temp.mp4")
        os.remove("temp.png")
        return Response(content=png_bytes, media_type="image/png", status_code=200)

    except subprocess.CalledProcessError:
        # If the frame cannot be found, return a 404 error
        os.remove("temp.mp4")
        return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)