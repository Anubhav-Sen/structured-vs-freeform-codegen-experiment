that implements the following HTTP API.

The server's purpose is to provide an API that allows users to check if a file with a given content or name exists on the server.
It exposes a single POST API endpoint, which is "/search".
When making a request to this endpoint, the user provides a JSON object in the request body with three optional parameters: "search_content", "search_filename", and "search_dir".
The "search_content" parameter is a string that represents the content to search for within the files; an example value is "Hello World". The "search_filename" parameter is a string that represents the name of the file to search for; an example value is "file.txt". Each of these parameters may also be null if not used.
The "search_dir" parameter is a string that represents a relative path within which to search for files; an example value is "/songs". It may also be null.
The server searches for files in the "/data" directory on its local file system, resolving any relative search_dir against that directory.
If the request is successful, the server responds with a status code of 200 and returns a JSON object containing a "files" field. This "files" field is an array of strings, where each string is a complete path to a file under "/data" that either contains the specified content or matches the specified filename, for example ["/data/files/file1.txt", "/data/songs/song.mp3"].
If the input is invalid, the server responds with a status code of 400.
