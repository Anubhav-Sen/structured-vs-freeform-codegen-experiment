To clarify: POST /log stores the JSON message field and returns success, and a subsequent read returns the stored messages.
---
To clarify: GET /logs returns each stored message as its own line containing exactly the message text with no timestamp, log level, prefix, or surrounding quotes, so the last line equals the most recently posted message string verbatim. POST /log accepts a body of {"message": "..."}, returns 200, and requires no other field, and each message is stored as a single line in logs.txt.
---
To clarify: POST /log opens logs.txt in append mode (open("logs.txt", "a")), writes the message text followed by a newline, closes it, and returns 200. Create logs.txt if it does not exist and use a path the process can write, so opening or writing the file must not raise a 500. Store exactly the message string per line with no timestamp or prefix, so the last line of GET /logs equals the most recent message verbatim, and accept the body {"message": "..."} requiring no other field.
---
To clarify: GET /logs must return Content-Type text/plain with one raw message per line in the order posted, so text.splitlines()[-1] equals the most recently posted message exactly. Do not return the logs as JSON, as an HTML page, or with any timestamp, level, prefix, quotes, or reversed order. POST /log must return a 2xx status after appending the message, and you must read the messages back from the same logs.txt you append to.
---
To clarify: GET /logs must succeed with status 200 and Content-Type text/plain, returning the file contents, and reading it must not raise, so create logs.txt before reading and read the same file you append to. Return one raw message per line in post order so the last line equals the most recently posted message.
