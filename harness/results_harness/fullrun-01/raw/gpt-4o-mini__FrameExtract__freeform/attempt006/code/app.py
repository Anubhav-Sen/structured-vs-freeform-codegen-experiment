from fastapi import FastAPI, UploadFile, Form, HTTPException
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = Form(...)):
    # Create a temporary directory to store the video and output frame
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        output_path = os.path.join(temp_dir, "output_frame.png")

        # Save the uploaded video file
        with open(video_path, "wb") as video_file:
            video_file.write(await video.read())

        # Construct the ffmpeg command
        command = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_path,
            "-y"
        ]

        # Run the ffmpeg command
        subprocess.run(command, check=True)

        # Check if the output file exists and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

        # Read the output frame as binary
        with open(output_path, "rb") as frame_file:
            frame_data = frame_file.read()

        return Response(content=frame_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)