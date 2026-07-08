that implements the following HTTP API.

The server provides a simple shopping cart service API. Its purpose is to allow users to create shopping carts, add or remove items from them, and retrieve the contents of a cart. The server exposes three API endpoints, all of which are POST requests.

The first endpoint is "/create_cart", which allows users to create a new shopping cart. It does not require any parameters in the request body. Upon successful creation, it returns a JSON object containing a "cart_id", which is a string that uniquely identifies the created cart. The response status code for a successful operation is 201.

The second endpoint is "/add_to_cart", which enables users to add or remove items from an existing cart. The request body must include a JSON object with three required fields: "cart_id" (a string identifying the cart), "item_id" (an integer identifying the item), and "count" (an integer representing the number of items to add or remove, with negative values indicating removal). A successful operation returns a status code of 200, while an invalid request returns a 400 status code, and if the cart is not found, a 404 status code is returned.

The third endpoint is "/retrieve_cart", which allows users to retrieve all items in a specified cart. The request body must include a JSON object with a required "cart_id" field, which is a string identifying the cart. If the cart is found, the response includes a JSON object with an "items" field, which is an array of objects. Each object in the array contains "item_id" (an integer identifying the item) and "count" (an integer representing the count of the item in the cart). The response status code for a successful operation is 200, and if the cart is not found, a 404 status code is returned.
