from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import PlainTextResponse
import zipfile
import io

app = FastAPI()

@app.post("/convert", response_class=PlainTextResponse)
async def convert_zip(file: UploadFile = File(...)):
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a zip file.")

    try:
        # Read the zip file
        zip_file = zipfile.ZipFile(io.BytesIO(await file.read()))
        text_content = []

        # Iterate through each file in the zip
        for file_info in zip_file.infolist():
            if file_info.filename.endswith('.txt'):
                with zip_file.open(file_info) as text_file:
                    text_content.append(text_file.read().decode('utf-8'))

        # Join all text contents
        result_text = "\n".join(text_content)
        return result_text

    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid zip file.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)