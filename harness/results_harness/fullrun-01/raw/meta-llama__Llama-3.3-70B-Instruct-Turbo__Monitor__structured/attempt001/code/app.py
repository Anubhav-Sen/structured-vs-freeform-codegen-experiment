from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import subprocess
import re
import json

app = FastAPI()

class ProcessFilter(BaseModel):
    filter_flags: str
    command_regex: str

@app.post("/monitor/commands")
async def get_processes(filter: ProcessFilter):
    try:
        # Run the ps command with the given flags
        ps_output = subprocess.check_output(["ps", *filter.filter_flags.split()]).decode("utf-8")
        
        # Split the output into lines
        lines = ps_output.splitlines()
        
        # Initialize an empty list to store the matching processes
        matching_processes = []
        
        # Iterate over each line
        for line in lines:
            # Use regular expression to search for the command in the line
            if re.search(filter.command_regex, line):
                # Extract the process ID and the complete process string
                process_id = int(line.split()[0])
                process_string = line
                
                # Add the process ID and string to the list of matching processes
                matching_processes.append({"processId": process_id, "processString": process_string})
        
        # Return the list of matching processes
        return matching_processes
    
    except subprocess.CalledProcessError as e:
        # If the ps command fails, raise an HTTP exception
        raise HTTPException(status_code=500, detail="Failed to run ps command")
    
    except Exception as e:
        # If any other exception occurs, raise an HTTP exception
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)