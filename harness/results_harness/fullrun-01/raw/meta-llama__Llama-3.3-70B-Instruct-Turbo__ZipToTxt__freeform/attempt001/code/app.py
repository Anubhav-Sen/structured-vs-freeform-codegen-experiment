from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Optional
import zipfile
import io

app = FastAPI()

class ConversionResponse(BaseModel):
    result: str

def convert_zip_to_text(zip_file: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(zip_file)) as zip_ref:
            text_content = ""
            for file in zip_ref.namelist():
                if file.endswith(".txt"):
                    with zip_ref.open(file) as f:
                        text_content += f.read().decode("utf-8")
            return text_content
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid zip file")

@app.post("/convert", response_class=PlainTextResponse)
async def convert(file: UploadFile = File(...)):
    if not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only zip files are supported")
    zip_file_content = await file.read()
    result = convert_zip_to_text(zip_file_content)
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)