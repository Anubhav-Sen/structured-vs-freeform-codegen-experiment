Clarification:
- POST /concatenate (valid uploads): return the concatenated PDF bytes with content type application/pdf
- non-PDF or missing input: response 4xx, not 500
---
Clarification:
- read each uploaded file from the multipart "files" field, merge all their pages in order into one PDF, and return the raw PDF bytes with Content-Type application/pdf
- the merged PDF must contain the sum of the input pages in order; do not return a JSON body
- if you use pypdf or PyPDF2, use the current API (PdfReader and PdfWriter with writer.add_page); the removed PdfFileReader / PdfFileMerger names raise errors
- reject missing or non-PDF input with a 4xx, not a 500
---
Clarification:
- for each item in the multipart "files" list, read its bytes (await file.read()) and open it with PdfReader(io.BytesIO(data)); do not pass the UploadFile object or a file path to PdfReader
- add every page of every reader to a single PdfWriter via writer.add_page(page)
- write the PdfWriter to an io.BytesIO buffer and return buffer.getvalue() with Content-Type application/pdf and status 200
- merging valid PDFs must not raise a 500; reject only genuinely missing or non-PDF input with a 4xx
---
Clarification:
- use pypdf's PdfReader and PdfWriter only: reader = PdfReader(io.BytesIO(data)), then for page in reader.pages add it with writer.add_page(page), then writer.write(out_buffer) and return out_buffer.getvalue()
- the two uploaded sample PDFs are valid, so a 500 means an API misuse; do not use the removed PdfFileReader or PdfFileMerger and do not pass an UploadFile or a path to PdfReader
