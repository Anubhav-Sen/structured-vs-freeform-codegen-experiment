import os
import subprocess
from fastapi import FastAPI, File, UploadFile, Form, Response
from fastapi.responses import JSONResponse
from typing import Optional

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = File(...)):
    try:
        # Save the uploaded video to a temporary file
        with open("temp.mp4", "wb") as f:
            f.write(video.file.read())

        # Extract the frame using ffmpeg
        command = f"ffmpeg -i temp.mp4 -vf select='eq(pict_type\,PICT_TYPE_I)' -vframes {frameNumber} output.png"
        subprocess.run(command, shell=True, check=True)

        # Check if the frame was extracted successfully
        if not os.path.exists("output.png"):
            return JSONResponse(content={"error": f"Frame at index {frameNumber} could not be found."}, status_code=404)

        # Return the extracted frame as binary data
        with open("output.png", "rb") as f:
            return Response(content=f.read(), media_type="image/png")

    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

    finally:
        # Clean up temporary files
        if os.path.exists("temp.mp4"):
            os.remove("temp.mp4")
        if os.path.exists("output.png"):
            os.remove("output.png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)