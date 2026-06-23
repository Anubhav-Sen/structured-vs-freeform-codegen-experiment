that implements the following HTTP API.

The server is designed to support a web application for merchants, allowing them to register, upload their wares, and enabling users to retrieve the offered items. It provides four main API endpoints.

The first endpoint is a POST request at `/merchants/register`, which allows a new merchant to register by providing a JSON object containing their `email`, `name`, and `password`, all strings and all required. A successful registration returns a 201 status code, while invalid input results in a 400 status code.

The second endpoint is a POST request at `/merchants/login`, which authenticates a merchant using their `email` and `password`. The request body must be a JSON object with these two string fields. Upon successful login, a 200 status code is returned along with a Set-Cookie header and a JSON body that is the string "Login successful". If authentication fails, a 401 status code is returned with a JSON object containing an `error` field whose value is "Invalid email or password".

The third endpoint is a POST request at `/merchants/upload-wares`, which allows a merchant to upload their wares as a string in CSV format. The request body must be a JSON object with a `csv` string field that is a valid CSV with columns for name, description, and price. This endpoint requires cookie authentication. A successful upload returns a 200 status code, an invalid CSV format results in a 400 status code, and unauthorized access due to a missing or incorrect cookie results in a 401 status code.

The fourth endpoint is a GET request at `/wares`, which retrieves a list of wares. It accepts two optional query parameters: `minPrice` (a float number) for a minimum price and `maxPrice` (a float number) for a maximum price. The response is rendered as an HTML table, where each row includes the ware name, the ware price, the ware description, and the merchant email. A successful retrieval returns a 200 status code. This endpoint requires cookie authentication.

The server uses cookie authentication (an API key sent in the AUTH_COOKIE cookie) for secure access to the upload-wares and wares endpoints.
