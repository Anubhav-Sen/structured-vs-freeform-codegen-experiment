from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str, frameNumber: int, video: UploadFile = File(...)):
    # Create a temporary directory to store the uploaded video and output image
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        output_image_path = os.path.join(temp_dir, "output.png")

        # Save the uploaded video file
        with open(video_path, "wb") as video_file:
            video_file.write(await video.read())

        # Construct the ffmpeg command
        command = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_image_path,
            "-y"
        ]

        # Run the ffmpeg command
        subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Check if the output image was created and is not empty
        if not os.path.exists(output_image_path) or os.path.getsize(output_image_path) == 0:
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

        # Read the output image and return it
        with open(output_image_path, "rb") as image_file:
            image_bytes = image_file.read()
        
        return Response(content=image_bytes, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)