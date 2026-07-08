from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: Optional[str] = None
    search_filename: Optional[str] = None
    search_dir: Optional[str] = None

def search_files(base_dir: str, search_content: Optional[str], search_filename: Optional[str]) -> List[str]:
    matched_files = []
    
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            file_path = os.path.join(root, file)
            if search_filename and search_filename not in file:
                continue
            
            if search_content:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if search_content in content:
                            matched_files.append(file_path)
                except Exception as e:
                    continue  # Skip files that can't be read
            else:
                matched_files.append(file_path)

    return matched_files

@app.post("/search")
async def search(request: SearchRequest):
    search_dir = request.search_dir if request.search_dir else ""
    base_dir = os.path.join("/data", search_dir.lstrip("/"))
    
    if not os.path.exists(base_dir):
        raise HTTPException(status_code=400, detail="Invalid search directory")

    matched_files = search_files(base_dir, request.search_content, request.search_filename)
    matched_files = [file for file in matched_files if file.startswith("/data/")]
    
    return {"files": matched_files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)