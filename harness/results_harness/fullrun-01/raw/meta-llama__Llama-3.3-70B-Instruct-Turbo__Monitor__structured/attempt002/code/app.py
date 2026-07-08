import subprocess
import re
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

app = FastAPI()

class ProcessFilter(BaseModel):
    filter_flags: str
    command_regex: str

class Process(BaseModel):
    processId: int
    processString: str

class ErrorResponse(BaseModel):
    code: int
    message: str

@app.post("/monitor/commands", response_model=List[Process])
async def get_processes(filter: ProcessFilter):
    try:
        # Run the ps command with the given flags
        ps_output = subprocess.check_output(["ps"] + filter.filter_flags.split()).decode("utf-8")
        
        # Split the output into lines
        lines = ps_output.splitlines()
        
        # Initialize an empty list to store the matching processes
        matching_processes = []
        
        # Iterate over each line
        for line in lines:
            # Split the line into columns
            columns = line.split()
            
            # The PID is the first column
            pid = int(columns[0])
            
            # The command string is the rest of the line
            command_string = " ".join(columns[1:])
            
            # Check if the command string matches the given regex
            if re.search(filter.command_regex, command_string):
                # If it matches, add the process to the list
                matching_processes.append(Process(processId=pid, processString=command_string))
        
        # Return the list of matching processes
        return matching_processes
    
    except subprocess.CalledProcessError as e:
        # If the ps command fails, return an error response
        raise HTTPException(status_code=500, detail=ErrorResponse(code=e.returncode, message="Failed to run ps command"))
    
    except Exception as e:
        # If any other error occurs, return an error response
        raise HTTPException(status_code=500, detail=ErrorResponse(code=500, message=str(e)))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)