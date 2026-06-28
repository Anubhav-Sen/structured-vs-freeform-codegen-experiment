from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
import json

app = FastAPI()

class ProcessInfo(BaseModel):
    processId: int
    processString: str

class RequestBody(BaseModel):
    filter_flags: str = None
    command_regex: str

class ErrorResponse(BaseModel):
    code: int
    message: str

@app.post("/monitor/commands")
async def monitor_commands(request_body: RequestBody):
    try:
        # Use the ps command to get the list of running processes
        if request_body.filter_flags:
            ps_command = f"ps {request_body.filter_flags}"
        else:
            ps_command = "ps aux"
        
        # Execute the ps command and capture the output
        output = subprocess.check_output(ps_command, shell=True).decode("utf-8")
        
        # Split the output into lines
        lines = output.splitlines()
        
        # Initialize an empty list to store the process information
        processes = []
        
        # Iterate over the lines
        for line in lines[1:]:
            # Split the line into columns
            columns = line.split()
            
            # Extract the process ID and command string
            process_id = int(columns[0])
            command_string = " ".join(columns[4:])
            
            # Check if the command string matches the regular expression
            if re.match(request_body.command_regex, command_string):
                # Create a ProcessInfo object and add it to the list
                processes.append(ProcessInfo(processId=process_id, processString=command_string))
        
        # Return the list of process information
        return processes
    
    except subprocess.CalledProcessError as e:
        # Raise an HTTP exception with a 500 status code and an error message
        raise HTTPException(status_code=500, detail=ErrorResponse(code=500, message="Failed to execute the ps command").dict())
    
    except Exception as e:
        # Raise an HTTP exception with a 500 status code and an error message
        raise HTTPException(status_code=500, detail=ErrorResponse(code=500, message=str(e)).dict())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)