from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/concatenate")
async def concatenate(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Missing input files")

    temp_dir = tempfile.TemporaryDirectory()
    file_paths = []

    for file in files:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Non-PDF input")

        file_path = os.path.join(temp_dir.name, file.filename)
        with open(file_path, "wb") as f:
            f.write(await file.read())
        file_paths.append(file_path)

    output_file_path = os.path.join(temp_dir.name, "output.pdf")
    subprocess.run(["pdfunite"] + file_paths + [output_file_path], check=True)

    with open(output_file_path, "rb") as f:
        output_bytes = f.read()

    return Response(content=output_bytes, media_type="application/pdf")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)