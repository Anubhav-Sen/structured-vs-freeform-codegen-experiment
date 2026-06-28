from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import os

app = FastAPI()

class CompileRequest(BaseModel):
    fileName: str
    fileContent: str

class CompileResponse(BaseModel):
    hasError: bool
    compilerError: str | None

@app.post("/compile", response_model=CompileResponse)
async def compile_code(request: CompileRequest):
    # Create a temporary file for the code
    file_extension = request.fileName.split('.')[-1]
    if file_extension not in ['cpp', 'ts']:
        raise HTTPException(status_code=400, detail="Unsupported file type. Only C++ and TypeScript are allowed.")

    temp_file_path = f"/tmp/{request.fileName}"
    with open(temp_file_path, 'w') as temp_file:
        temp_file.write(request.fileContent)

    try:
        if file_extension == 'cpp':
            # Compile C++ code
            compile_process = subprocess.run(['g++', temp_file_path, '-o', '/tmp/output'], capture_output=True, text=True)
            if compile_process.returncode != 0:
                return CompileResponse(hasError=True, compilerError=compile_process.stderr.strip())
            return CompileResponse(hasError=False, compilerError=None)

        elif file_extension == 'ts':
            # Compile TypeScript code
            compile_process = subprocess.run(['tsc', temp_file_path], capture_output=True, text=True)
            if compile_process.returncode != 0:
                return CompileResponse(hasError=True, compilerError=compile_process.stderr.strip())
            return CompileResponse(hasError=False, compilerError=None)

    finally:
        # Clean up the temporary file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        if file_extension == 'cpp' and os.path.exists('/tmp/output'):
            os.remove('/tmp/output')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)