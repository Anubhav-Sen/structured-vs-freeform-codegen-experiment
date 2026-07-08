from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import os
import tempfile

app = FastAPI()

class CompileRequest(BaseModel):
    fileName: str
    fileContent: str

@app.post("/compile")
async def compile_code(request: CompileRequest):
    # Determine the file extension
    file_extension = request.fileName.split('.')[-1]
    
    # Create a temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create the file with the provided content
        file_path = os.path.join(temp_dir, request.fileName)
        with open(file_path, 'w') as code_file:
            code_file.write(request.fileContent)

        # Compile based on the file type
        if file_extension == "ts":
            # Compile TypeScript
            compile_command = ["tsc", file_path]
        elif file_extension == "cpp":
            # Compile C++
            compile_command = ["g++", file_path, "-o", os.path.join(temp_dir, "output")]
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")

        # Run the compilation command
        try:
            result = subprocess.run(compile_command, capture_output=True, text=True, check=True)
            return {"hasError": False, "compilerError": None}
        except subprocess.CalledProcessError as e:
            return {"hasError": True, "compilerError": e.stderr.strip()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)