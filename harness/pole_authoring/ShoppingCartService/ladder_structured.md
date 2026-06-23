Clarification:
- adding an item already in the cart: adjust that item's existing count; do not add a second line for it
- /retrieve_cart: exactly one entry per item_id, carrying the net count
---
Clarification:
- each item_id appears at most once in the cart, carrying the summed count of all its add and remove operations
- when an item's cumulative count reaches 0 or below, remove it; /retrieve_cart must not list an item whose net count is 0
- POST /create_cart takes no body and returns 200 with a JSON object containing "cart_id"; /add_to_cart and /retrieve_cart take a JSON body and all three are POST
---
Clarification:
- POST /create_cart takes no request body: accept an empty POST and return a JSON object with a "cart_id"; do not require any field, since a required body would 422 the empty create
- POST /add_to_cart accepts {cart_id, item_id (int), count (int)} and returns 200; a negative count is a removal and is valid, so do not reject it with a 400
- keep one line per item_id holding the summed count; when an item's running total reaches exactly 0, drop it so /retrieve_cart does not list it
- after adding item 2 once and removing it once, item 2 is gone, so /retrieve_cart returns exactly the items with a nonzero net count
---
Clarification:
- item_id is an integer: declare it as int in the add_to_cart body and key stored items by that integer; do not require a string
- POST /create_cart takes no body and returns a JSON object with cart_id; POST /add_to_cart returns 200 for any valid count including a negative one, and a running total of exactly 0 removes the item so /retrieve_cart lists only nonzero items
