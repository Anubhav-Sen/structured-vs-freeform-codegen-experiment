from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import PlainTextResponse
import zipfile
import io

app = FastAPI()

@app.post("/convert", response_class=PlainTextResponse)
async def convert_zip_to_text(file: UploadFile = File(...)):
    # Check if the uploaded file is a zip
    if not file.filename.endswith('.zip'):
        raise HTTPException(status_code=400, detail="Uploaded file must be a zip file.")
    
    try:
        # Read the uploaded zip file
        contents = await file.read()
        zip_file = zipfile.ZipFile(io.BytesIO(contents))
        
        text_parts = []
        
        # Iterate over each file in the zip
        for member in zip_file.namelist():
            # Only process files (not directories) and only text files
            if not member.endswith('/'):
                with zip_file.open(member) as f:
                    try:
                        # Read file as text, using utf-8 encoding
                        file_content = f.read().decode('utf-8')
                        text_parts.append(file_content)
                    except UnicodeDecodeError:
                        # Skip files that are not valid text
                        continue
        
        # Concatenate all text files
        full_text = '\n'.join(text_parts)
        return full_text
        
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid zip file.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"An error occurred while processing the file: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)