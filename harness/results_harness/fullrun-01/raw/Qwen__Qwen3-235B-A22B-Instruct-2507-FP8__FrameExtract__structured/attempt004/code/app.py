from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
import tempfile
import subprocess
import os

app = FastAPI()

@app.post("/extract")
async def extract_frame(
    video: UploadFile = File(...),
    videoFileName: str = Form(...),
    frameNumber: int = Form(...)
):
    # Create a temporary file to save the uploaded video
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
        content = await video.read()
        temp_video.write(content)
        temp_video_path = temp_video.name

    try:
        # Create a temporary file for the output image
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_image:
            temp_image_path = temp_image.name

        # Use ffmpeg to extract the specific frame
        # select=eq(n\\,<frameNumber>) - selects frame with index equal to frameNumber (zero-based)
        # -vframes 1 - outputs only one frame
        result = subprocess.run([
            "ffmpeg",
            "-i", temp_video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            temp_image_path,
            "-y"  # Overwrite output file without asking
        ], capture_output=True, text=True)

        # Check if the frame was extracted successfully
        if result.returncode != 0:
            # Clean up
            os.unlink(temp_video_path)
            os.unlink(temp_image_path)
            # If ffmpeg failed, it might be because the frame index is out of range
            raise HTTPException(
                status_code=404,
                detail=f"Frame at index {frameNumber} could not be found."
            )

        # Read the extracted image
        with open(temp_image_path, "rb") as f:
            image_bytes = f.read()

        # Clean up temporary files
        os.unlink(temp_video_path)
        os.unlink(temp_image_path)

        # Return the image as PNG
        return Response(content=image_bytes, media_type="image/png")

    except Exception as e:
        # Clean up in case of any error
        if os.path.exists(temp_video_path):
            os.unlink(temp_video_path)
        if 'temp_image_path' in locals() and os.path.exists(temp_image_path):
            os.unlink(temp_image_path)
        # Re-raise the exception if it's not an HTTPException
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=404,
            detail=f"Frame at index {frameNumber} could not be found."
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)