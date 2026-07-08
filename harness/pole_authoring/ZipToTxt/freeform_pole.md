that implements the following HTTP API.

The server is designed to accept a zip file and return a single text file by concatenating the contents of all text files within the zip.
It exposes one API endpoint, which is accessible via the path "/convert".
This endpoint takes a POST request with a multipart/form-data request body.
The request body must include a parameter named "file", which is a binary string representing the zip file to be converted.
Upon successful conversion, the server responds with a status code of 200 and returns the result as a plain text string.
If the input is invalid, the server responds with a status code of 400, indicating an error in the request.
