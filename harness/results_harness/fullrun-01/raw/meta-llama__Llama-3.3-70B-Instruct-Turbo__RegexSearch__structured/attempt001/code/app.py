from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import re
import json

app = FastAPI()

class ErrorResponse(BaseModel):
    error: str

class SearchResponse(BaseModel):
    files: list[str]

@app.get("/search", response_model=SearchResponse, responses={
    200: {"description": "A list of files matching the regex"},
    400: {"description": "Invalid input", "model": ErrorResponse},
    500: {"description": "Internal server error", "model": ErrorResponse}
})
async def search_files(regex: str, directory: str = "", recursive: bool = False):
    try:
        # Compile the regex pattern
        pattern = re.compile(regex)
    except re.error as e:
        raise HTTPException(status_code=400, detail=f"Invalid regex: {e}")

    # Set the root directory
    root_dir = os.path.join(os.getcwd(), "files")

    # Set the search directory
    search_dir = os.path.join(root_dir, directory)

    # Check if the search directory exists
    if not os.path.exists(search_dir):
        raise HTTPException(status_code=400, detail=f"Directory '{search_dir}' does not exist")

    # Initialize the list of matching files
    matching_files = []

    # Search for files
    if recursive:
        for root, dirs, files in os.walk(search_dir):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r") as f:
                        content = f.read()
                        if pattern.search(content):
                            # Calculate the relative path
                            relative_path = os.path.relpath(file_path, search_dir)
                            matching_files.append(relative_path)
                except Exception as e:
                    raise HTTPException(status_code=500, detail=f"Error reading file '{file_path}': {e}")
    else:
        for file in os.listdir(search_dir):
            file_path = os.path.join(search_dir, file)
            if os.path.isfile(file_path):
                try:
                    with open(file_path, "r") as f:
                        content = f.read()
                        if pattern.search(content):
                            matching_files.append(file)
                except Exception as e:
                    raise HTTPException(status_code=500, detail=f"Error reading file '{file_path}': {e}")

    return {"files": matching_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)