import subprocess
import re
from fastapi import FastAPI, Request, Response
from pydantic import BaseModel
from typing import Optional

app = FastAPI()

class ProcessRequest(BaseModel):
    filter_flags: Optional[str] = None
    command_regex: str

class ProcessResponse(BaseModel):
    processId: int
    processString: str

@app.post("/monitor/commands")
async def monitor_commands(request: ProcessRequest):
    try:
        if request.filter_flags is None:
            ps_args = ["ps", "aux"]
        else:
            ps_args = ["ps"] + request.filter_flags.split()
        
        result = subprocess.run(ps_args, capture_output=True, text=True)
        if result.returncode != 0:
            return Response(status_code=200, content="[]")
        
        lines = result.stdout.splitlines()
        # Skip the header row
        lines = lines[1:]
        
        processes = []
        for line in lines:
            columns = line.split()
            # The PID is the second column in "ps aux" output
            pid = int(columns[1])
            command_string = ' '.join(columns[10:])
            if re.search(request.command_regex, command_string):
                processes.append({"processId": pid, "processString": command_string})
        
        return Response(status_code=200, content=str(processes).replace("'", '"'))
    
    except Exception as e:
        return Response(status_code=200, content="[]")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)