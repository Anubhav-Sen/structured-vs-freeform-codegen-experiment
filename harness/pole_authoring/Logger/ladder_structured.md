Clarification:
- POST /log: stores the JSON message field; returns success
- a subsequent read returns the stored messages
---
Clarification:
- GET /logs returns each stored message as its own line containing exactly the message text: no timestamp, no log level, no prefix, no surrounding quotes
- the last line of GET /logs must equal the most recently posted message string verbatim
- POST /log accepts {"message": "..."} and returns 200; require no other field
- store each message as a single line in logs.txt
---
Clarification:
- POST /log opens logs.txt in append mode (open("logs.txt", "a")), writes the message text followed by a newline, closes it, and returns 200
- create logs.txt if it does not exist and use a path the process can write; opening or writing the file must not raise a 500
- store exactly the message string per line with no timestamp or prefix, so GET /logs last line equals the most recent message verbatim
- accept the body {"message": "..."} and require no other field
---
Clarification:
- GET /logs must return Content-Type text/plain with one raw message per line in the order posted, so text.splitlines()[-1] equals the most recently posted message exactly
- do not return the logs as JSON, as an HTML page, or with any timestamp, level, prefix, quotes, or reversed order
- POST /log must return a 2xx status after appending the message, and you must read the messages back from the same logs.txt you append to
---
Clarification:
- GET /logs must succeed with status 200 and Content-Type text/plain, returning the file contents; reading it must not raise, so create logs.txt before reading and read the same file you append to
- return one raw message per line in post order so the last line equals the most recently posted message
