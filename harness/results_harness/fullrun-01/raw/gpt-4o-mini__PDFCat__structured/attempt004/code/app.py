from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
import subprocess
import os
import tempfile

app = FastAPI()

@app.post("/concatenate", response_class=Response)
async def concatenate_pdfs(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="Invalid input or missing files.")
    
    pdf_files = []
    
    try:
        # Create a temporary directory to store uploaded files
        with tempfile.TemporaryDirectory() as temp_dir:
            for file in files:
                if not file.filename.endswith('.pdf'):
                    raise HTTPException(status_code=400, detail="Invalid input or missing files.")
                
                file_path = os.path.join(temp_dir, file.filename)
                with open(file_path, "wb") as f:
                    content = await file.read()
                    f.write(content)
                pdf_files.append(file_path)

            # Define the output file path
            output_pdf_path = os.path.join(temp_dir, "concatenated.pdf")
            
            # Use pdfunite to concatenate the PDF files
            subprocess.run(["pdfunite"] + pdf_files + [output_pdf_path], check=True)

            # Read the concatenated PDF file
            with open(output_pdf_path, "rb") as f:
                concatenated_pdf = f.read()

        return Response(content=concatenated_pdf, media_type="application/pdf")

    except subprocess.CalledProcessError:
        raise HTTPException(status_code=500, detail="An error occurred while processing the files.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)