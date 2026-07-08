from fastapi import FastAPI, File, UploadFile, HTTPException
from starlette.responses import PlainTextResponse
import zipfile
import io

app = FastAPI(
    title="ZipToTxt",
    description="A simple webapp API for converting zip files into a single text file.",
    version="1.0.11"
)

@app.post(
    "/convert",
    response_class=PlainTextResponse,
    summary="Convert a zip file to a text file",
    description="Convert a zip file into a single text file, concatenating the contents of all text files in the zip."
)
async def convert_zip_to_text(file: UploadFile = File(...)):
    # Check if the uploaded file is a zip file
    if not file.filename.lower().endswith('.zip'):
        raise HTTPException(status_code=400, detail="Uploaded file must be a zip file")
    
    try:
        # Read the uploaded zip file
        content = await file.read()
        zip_file = zipfile.ZipFile(io.BytesIO(content))
        
        text_output = ""
        
        # Process each file in the zip
        for zip_info in zip_file.infolist():
            # Skip directories
            if zip_info.is_dir():
                continue
                
            # Read the file
            with zip_file.open(zip_info) as f:
                try:
                    # Try to decode as text
                    file_content = f.read().decode('utf-8')
                    # Add filename as header and then the content
                    text_output += f"--- {zip_info.filename} ---\n"
                    text_output += file_content + "\n\n"
                except UnicodeDecodeError:
                    # Skip binary files
                    continue
        
        # If no text files were found
        if not text_output:
            text_output = "No text files found in the zip archive.\n"
            
        return text_output
        
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid zip file")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing zip file: {str(e)}")

# Run the server
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)