from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
from typing import List, Dict

app = FastAPI()

class MonitorRequest(BaseModel):
    filter_flags: str = "aux -T"
    command_regex: str

class ProcessInfo(BaseModel):
    processId: int
    processString: str

@app.post("/monitor/commands", response_model=List[ProcessInfo])
async def monitor_commands(request: MonitorRequest):
    try:
        # Execute the ps command with the provided filter flags
        command = f"ps {request.filter_flags}"
        result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
        
        # Split the output into lines and filter based on the regex
        processes = result.stdout.strip().split('\n')[1:]  # Skip the header line
        matching_processes = []

        for process in processes:
            # Extract the PID and the command string
            parts = process.split(None, 1)  # Split only on the first whitespace
            if len(parts) < 2:
                continue
            pid = int(parts[0])
            command_string = parts[1]

            # Check if the command string matches the regex
            if re.search(request.command_regex, command_string):
                matching_processes.append(ProcessInfo(processId=pid, processString=command_string))

        return matching_processes

    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail="Error executing command")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)