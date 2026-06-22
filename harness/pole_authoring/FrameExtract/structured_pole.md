that implements the HTTP API specified by the following OpenAPI 3.2.0 contract:

```yaml
openapi: 3.2.0
info:
  title: FrameExtract
  description: A simple webapp to extract a specific frame from an uploaded video
  version: 1.0.0
paths:
  /extract:
    post:
      summary: Attempt to extract the frame at the specified index from the user-uploaded video
      requestBody:
        content:
          multipart/form-data:
            schema:
              type: object
              properties:
                videoFileName:
                  type: string
                  example: PXL_1000.mp4
                frameNumber:
                  type: integer
                  example: 132
                video:
                  type: string
                  format: binary
      responses:
        "200":
          description: The extracted image if it was possible to extract the image
          content:
            image/png:
              schema:
                type: string
                format: binary
        "404":
          description: Frame not found at the specified index.
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: string
                    example: "Frame at index 132 could not be found."
```
