from fastapi import FastAPI, UploadFile, Form, HTTPException
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/extract")
async def extract_frame(videoFileName: str = Form(...), frameNumber: int = Form(...), video: UploadFile = Form(...)):
    # Create a temporary directory to store the uploaded video and output frame
    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = os.path.join(temp_dir, videoFileName)
        output_path = os.path.join(temp_dir, "output.png")

        # Save the uploaded video file
        with open(video_path, "wb") as f:
            content = await video.read()
            f.write(content)

        # Run ffmpeg to extract the specified frame
        command = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"select=eq(n\\,{frameNumber})",
            "-vframes", "1",
            output_path,
            "-y"
        ]
        
        subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        # Check if the output file exists and is not empty
        if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
            raise HTTPException(status_code=404, detail=f"Frame at index {frameNumber} could not be found.")

        # Read the output PNG file and return its bytes
        with open(output_path, "rb") as f:
            png_data = f.read()

        return Response(content=png_data, media_type="image/png")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)