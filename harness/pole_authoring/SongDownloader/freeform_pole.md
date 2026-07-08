that implements the following HTTP API.

The server is designed to provide access to songs stored on it.
Its primary purpose is to allow users to download songs by specifying the filename of the desired song.
The server exposes a single API endpoint at the path "/download".
This endpoint is accessed using the POST method.
When making a request to this endpoint, the client must provide a JSON object in the request body, which includes a single parameter named "filename".
This parameter is a string that specifies the name of the song file the user wishes to download, for example, "peters_mixtape.mp3".
Upon a successful request, the server responds with a bytestream of the song's content in the "audio/mpeg" format, indicating a successful streaming of the song with a 200 status code.
If the specified file does not exist on the server, it responds with a 404 status code, indicating that the file does not exist.
If the input provided is invalid, the server responds with a 400 status code, indicating an invalid input.
