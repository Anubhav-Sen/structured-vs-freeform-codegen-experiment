from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import json

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None
    search_filename: str | None
    search_dir: str | None

def search_files(search_content: str | None, search_filename: str | None, search_dir: str | None):
    data_dir = "/data"
    if search_dir:
        data_dir = os.path.join(data_dir, search_dir)
    
    matching_files = []
    for root, dirs, files in os.walk(data_dir):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and file == search_filename:
                matching_files.append(file_path)
            elif search_content:
                try:
                    with open(file_path, 'r') as f:
                        content = f.read()
                        if search_content in content:
                            matching_files.append(file_path)
                except Exception as e:
                    print(f"Error reading file {file_path}: {e}")
    
    return matching_files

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