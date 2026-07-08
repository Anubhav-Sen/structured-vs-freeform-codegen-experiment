import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

def search_files(search_content: Optional[str], search_filename: Optional[str], search_dir: str) -> List[str]:
    matches = []
    for root, dirs, files in os.walk(os.path.join("/data", search_dir or "")):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and file != search_filename:
                continue
            try:
                with open(file_path, "r") as f:
                    content = f.read()
                    if search_content and search_content not in content:
                        continue
                    matches.append(file_path)
            except Exception as e:
                print(f"Error reading file {file_path}: {e}")
    return matches

@app.post("/search")
async def search(search_request: SearchRequest):
    if not search_request.search_content and not search_request.search_filename:
        raise HTTPException(status_code=400, detail="Either search_content or search_filename must be provided")
    matches = search_files(search_request.search_content, search_request.search_filename, search_request.search_dir or "")
    return {"files": matches}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)