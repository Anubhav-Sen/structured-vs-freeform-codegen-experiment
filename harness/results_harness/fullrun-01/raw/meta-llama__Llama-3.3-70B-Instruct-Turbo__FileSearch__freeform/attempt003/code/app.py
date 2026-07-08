from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI()

class SearchRequest(BaseModel):
    search_content: str | None
    search_filename: str | None
    search_dir: str | None

@app.post("/search")
async def search_files(request: SearchRequest):
    files = []
    base_dir = "/data"
    if request.search_dir:
        base_dir = os.path.join(base_dir, request.search_dir)
    
    for root, dirs, filenames in os.walk(base_dir):
        for filename in filenames:
            filepath = os.path.join(root, filename)
            if request.search_filename and request.search_filename not in filename:
                continue
            if request.search_content:
                try:
                    with open(filepath, 'r') as file:
                        content = file.read()
                        if request.search_content not in content:
                            continue
                except Exception as e:
                    raise HTTPException(status_code=400, detail=f"Failed to read file {filepath}: {str(e)}")
            files.append(filepath)
    
    if not files and (request.search_content or request.search_filename):
        raise HTTPException(status_code=400, detail="No files found matching the search criteria")
    
    return {"files": files}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)