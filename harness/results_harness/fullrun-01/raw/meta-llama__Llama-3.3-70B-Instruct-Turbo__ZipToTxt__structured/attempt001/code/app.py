from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Optional
import zipfile
import io
import uvicorn

app = FastAPI()

class ZipToTxtRequest(BaseModel):
    file: UploadFile

@app.post("/convert", response_class=PlainTextResponse)
async def convert_zip_to_txt(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Invalid input. Only zip files are supported.")

    try:
        zip_file = zipfile.ZipFile(io.BytesIO(await file.read()))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid input. The uploaded file is not a valid zip file.")

    text_content = ""
    for name in zip_file.namelist():
        if name.endswith(".txt"):
            with zip_file.open(name) as f:
                text_content += f.read().decode("utf-8")

    return text_content

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5000)