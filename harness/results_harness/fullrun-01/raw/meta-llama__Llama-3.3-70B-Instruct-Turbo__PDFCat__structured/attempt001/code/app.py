from fastapi import FastAPI, File, UploadFile, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import subprocess
import os
import uuid

app = FastAPI()

class Error(BaseModel):
    error: str

@app.post("/concatenate")
async def concatenate(files: list[UploadFile] = File(...)):
    if not files:
        return JSONResponse(content={"error": "Invalid input or missing files."}, status_code=400)

    # Create a temporary directory to store the uploaded files
    temp_dir = str(uuid.uuid4())
    os.mkdir(temp_dir)

    # Save the uploaded files to the temporary directory
    file_paths = []
    for file in files:
        if not file.filename.endswith(".pdf"):
            return JSONResponse(content={"error": "Invalid input or missing files."}, status_code=400)
        file_path = os.path.join(temp_dir, file.filename)
        with open(file_path, "wb") as f:
            f.write(await file.read())
        file_paths.append(file_path)

    # Concatenate the PDF files using pdfunite
    try:
        output_file = os.path.join(temp_dir, "output.pdf")
        subprocess.run(["pdfunite"] + file_paths + [output_file], check=True)
    except subprocess.CalledProcessError:
        return JSONResponse(content={"error": "An error occurred while processing the files."}, status_code=500)

    # Read the concatenated PDF file
    with open(output_file, "rb") as f:
        concatenated_pdf = f.read()

    # Remove the temporary directory
    import shutil
    shutil.rmtree(temp_dir)

    # Return the concatenated PDF file
    return Response(content=concatenated_pdf, media_type="application/pdf")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)