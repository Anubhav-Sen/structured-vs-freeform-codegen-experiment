from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

def search_files(search_content: Optional[str], search_filename: Optional[str], search_dir: Optional[str]):
    data_dir = "/data"
    if search_dir:
        search_dir = os.path.join(data_dir, search_dir)
    else:
        search_dir = data_dir

    matching_files = []
    for root, dirs, files in os.walk(search_dir):
        for file in files:
            file_path = os.path.join(root, file)
            if (search_filename and search_filename not in file) and (search_content and not search_content_in_file(file_path, search_content)):
                continue
            if (search_filename and search_filename in file) or (search_content and search_content_in_file(file_path, search_content)):
                matching_files.append(file_path)

    return matching_files

def search_content_in_file(file_path: str, search_content: str):
    try:
        with open(file_path, 'r') as file:
            content = file.read()
            return search_content in content
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return False

@app.post("/search")
async def search(search_request: SearchRequest):
    try:
        matching_files = search_files(search_request.search_content, search_request.search_filename, search_request.search_dir)
        return {"files": matching_files}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)