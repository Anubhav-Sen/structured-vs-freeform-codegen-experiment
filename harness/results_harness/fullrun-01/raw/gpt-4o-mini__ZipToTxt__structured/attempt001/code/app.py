from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import PlainTextResponse
import zipfile
import io

app = FastAPI()

@app.post("/convert", response_class=PlainTextResponse)
async def convert_zip_to_text(file: UploadFile = File(...)):
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Invalid input: File must be a zip file.")

    try:
        # Read the zip file
        zip_file = zipfile.ZipFile(io.BytesIO(await file.read()))
        text_content = []

        # Iterate through each file in the zip
        for zip_info in zip_file.infolist():
            if zip_info.filename.endswith('.txt'):
                with zip_file.open(zip_info) as text_file:
                    text_content.append(text_file.read().decode('utf-8'))

        # Join all text contents into a single string
        return "\n".join(text_content)

    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid input: File is not a valid zip file.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)