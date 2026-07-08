from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
import subprocess
import os

app = FastAPI()

class ErrorResponse(BaseModel):
    error: str

@app.post("/convert", response_class=PlainTextResponse, responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
async def convert_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a PDF file.")

    try:
        # Save the uploaded file to a temporary location
        temp_file_path = f"/tmp/{file.filename}"
        with open(temp_file_path, "wb") as temp_file:
            content = await file.read()
            temp_file.write(content)

        # Use pdftotext to convert the PDF to text
        result = subprocess.run(['pdftotext', temp_file_path, '-'], capture_output=True, text=True)

        # Remove the temporary file
        os.remove(temp_file_path)

        if result.returncode != 0:
            raise HTTPException(status_code=500, detail="Error converting PDF to text.")

        return result.stdout.strip()

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)