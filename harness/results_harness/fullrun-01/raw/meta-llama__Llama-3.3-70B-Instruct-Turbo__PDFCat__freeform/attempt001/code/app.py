from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
import subprocess
import os
import uuid

app = FastAPI()

class ConcatenateRequest(BaseModel):
    files: list[UploadFile]

@app.post("/concatenate")
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")

    # Create a temporary directory to store the uploaded files
    temp_dir = str(uuid.uuid4())
    os.mkdir(temp_dir)

    # Save the uploaded files to the temporary directory
    file_paths = []
    for file in files:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        file_path = os.path.join(temp_dir, file.filename)
        with open(file_path, "wb") as f:
            f.write(await file.read())
        file_paths.append(file_path)

    # Concatenate the PDF files using pdfunite
    output_file = os.path.join(temp_dir, "concatenated.pdf")
    try:
        subprocess.run(["pdfunite"] + file_paths + [output_file], check=True)
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="An error occurred while processing the files.") from e

    # Read the concatenated PDF file and return it as a response
    with open(output_file, "rb") as f:
        response = Response(content=f.read(), media_type="application/pdf")

    # Clean up the temporary directory
    import shutil
    shutil.rmtree(temp_dir)

    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)