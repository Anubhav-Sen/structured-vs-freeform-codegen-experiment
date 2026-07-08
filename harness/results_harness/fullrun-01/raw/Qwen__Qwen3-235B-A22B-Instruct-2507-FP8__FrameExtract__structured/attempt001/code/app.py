from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
import tempfile
import subprocess
import os

app = FastAPI(title="FrameExtract", description="A simple webapp to extract a specific frame from an uploaded video", version="1.0.0")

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
        # Use ffmpeg to get the total number of frames in the video
        result = subprocess.run(
            [
                "ffmpeg", "-i", temp_video_path,
                "-vcodec", "copy", "-f", "null", "/dev/null"
            ],
            stderr=subprocess.PIPE,
            stdout=subprocess.PIPE
        )
        # Extract frame count from stderr (this is a simplified approach)
        # We'll instead use ffprobe if available, but since we can only use ffmpeg, we try to parse
        # Instead, we'll directly attempt to extract the frame at the given index

        # Calculate time position: assuming 30 fps as default if we can't detect
        # But we can use ffmpeg to seek by frame number using -vf "select"
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_image:
            temp_image_path = temp_image.name

        # Use ffmpeg to extract the specific frame by frame number
        # We'll use the select filter to choose the exact frame
        cmd = [
            "ffmpeg",
            "-i", temp_video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            "-f", "image2",
            "-c:v", "png",
            temp_image_path,
            "-y"  # Overwrite output file without asking
        ]

        result = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.PIPE)

        # Check if the frame was extracted
        if result.returncode != 0 or not os.path.exists(temp_image_path) or os.path.getsize(temp_image_path) == 0:
            os.unlink(temp_image_path)
            raise HTTPException(
                status_code=404,
                detail=f"Frame at index {frameNumber} could not be found."
            )

        # Read the extracted image
        with open(temp_image_path, "rb") as f:
            image_data = f.read()

        # Clean up the temporary image file
        os.unlink(temp_image_path)

        # Return the image as PNG
        return Response(content=image_data, media_type="image/png")

    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail=f"Frame at index {frameNumber} could not be found."
        )
    finally:
        # Clean up the temporary video file
        if os.path.exists(temp_video_path):
            os.unlink(temp_video_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)