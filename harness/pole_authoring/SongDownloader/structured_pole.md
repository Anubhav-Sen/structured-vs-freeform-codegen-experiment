that implements the HTTP API specified by the following OpenAPI 3.2.0 contract:

```yaml
openapi: 3.2.0
info:
  title: SongDownloader
  description: A simple webapp API for providing the songs stored on this server
  version: 1.0.11
paths:
  /download:
    post:
      summary: Retrieve the chosen song from the server
      description: Given the specified song as filename, the server returns a bytestream of that file's content
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              properties:
                filename:
                  type: string
                  example: peters_mixtape.mp3
      responses:
        '200':
          description: Successful streaming of the song.
          content:
            audio/mpeg:
              schema:
                type: string
                format: binary
        '404':
          description: File does not exist
        '400':
          description: Invalid input
```
