import os
import tempfile
import subprocess
from typing import List
from fastapi import FastAPI, File, UploadFile, HTTPException
from starlette.responses import Response

app = FastAPI()

@app.post("/concatenate")
async def concatenate_pdfs(files: List[UploadFile] = File(...)):
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    # Create a temporary directory to store uploaded files
    with tempfile.TemporaryDirectory() as temp_dir:
        input_paths = []
        try:
            # Save uploaded PDF files to the temporary directory
            for file in files:
                # Ensure the file is a PDF by checking the content type
                if not file.content_type == "application/pdf":
                    raise HTTPException(status_code=400, detail="Invalid input or missing files.")
                
                input_path = os.path.join(temp_dir, file.filename)
                with open(input_path, "wb") as f:
                    f.write(await file.read())
                input_paths.append(input_path)
            
            # Define output file path
            output_path = os.path.join(temp_dir, "concatenated.pdf")
            
            # Use pdfunite to concatenate PDFs
            result = subprocess.run(
                ["pdfunite"] + input_paths + [output_path],
                capture_output=True
            )
            
            # Check if pdfunite was successful
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
            
            # Read the concatenated PDF file
            with open(output_path, "rb") as f:
                concatenated_pdf = f.read()
            
            # Return the concatenated PDF as binary response
            return Response(content=concatenated_pdf, media_type="application/pdf")
        
        except Exception as e:
            raise HTTPException(status_code=500, detail="An error occurred while processing the files.")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)