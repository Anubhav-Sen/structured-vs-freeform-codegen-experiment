# Failure detail — fullrun-01

*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and `run.log`. Use §A to target **refinements** (functional test failures) and §B to target **system fixes** (`--rerun-system` / `--adjust-system`). Companion to `summary.md`.*

## A. Functional failures (refinement targets)

92 cells built and ran but failed ≥1 functional test. Each entry lists the failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note must clarify. Tests not listed passed.

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Calculator|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 0

- ❌ **malformed_epxressions**

  - GET 'http://localhost:12345/calculator' not 400: 200 OK

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ClickCount|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 404 but got 400 for clicks

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /messages not ok: 422 Unprocessable Entity

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageConverter|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 230.000000

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageConverter|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 0.000000

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **image_post**

  - Image upload failed: {"detail":{"error":"Internal server error"}}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **image_post**

  - Image upload failed: {"detail":"'NoneType' object has no attribute 'startswith'"}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|PDFCat|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"value_error","loc":["body","profile_page"],"msg":"Value error, Expected UploadFile, received: <class 'str'>","input":"<html><body><h1>user1! Welcome to my profile</h1></body></html>","ctx":{"error":{}}}]}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"bytes_type","loc":["body","profile_photo"],"msg":"Input should be a valid bytes","input":{"filename":"profile_photo.png","file":{"_file":{},"_max_size":1048576,"_rolled":false,"_TemporaryFileArgs":{"mode":"w+b","buffering":-1,"suffix":null,"prefix":null,"encoding":null,"newline":null,"dir":null,"errors":null}},"size":653750,"headers":{"content-disposition":"form-data; name=\"profile_photo\"; filename=\"profile_photo.png\"","content-type":"image/png"}}}]}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|RecommendationService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /recommender not ok: 500 Internal Server Error

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=401

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 415 Unsupported Media Type

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Unsubscribe|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 422 Unprocessable Entity

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /entries not 201: 400 Bad Request

### `gpt-4o-mini|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `gpt-4o-mini|ClickCount|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `gpt-4o-mini|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `gpt-4o-mini|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 400 Bad Request

### `gpt-4o-mini|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /messages not ok: 422 Unprocessable Entity

### `gpt-4o-mini|Forum|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `gpt-4o-mini|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **frame_extract**

### `gpt-4o-mini|ImageConverter|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 230.000000

### `gpt-4o-mini|ImageConverter|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 230.000000

### `gpt-4o-mini|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **image_post**

  - Incorrect mimetype (image/jpeg)

### `gpt-4o-mini|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Logger|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Monitor|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 400 and message: '{"detail":{"code":1,"message":"invalid literal for int() with base 10: 'root'"}}'

### `gpt-4o-mini|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: '{"detail":"Error executing command"}'

### `gpt-4o-mini|ProductCatalog|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /search for blue returned no results

### `gpt-4o-mini|ProductCatalog|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /add not ok: 422 Unprocessable Entity

### `gpt-4o-mini|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null},{"type":"value_error","loc":["body","profile_page"],"msg":"Value error, Expected UploadFile, received: <class 'str'>","input":"<html><body><h1>user1! Welcome to my profile</h1></body></html>","ctx":{"error":{}}}]}

### `gpt-4o-mini|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null}]}

### `gpt-4o-mini|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST recipe upload not ok: 422 Unprocessable Entity

### `gpt-4o-mini|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /recommender not ok: 500 Internal Server Error

### `gpt-4o-mini|RegexSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_download**

  - Response content is not valid {'files': ['a/file3.txt', 'a/file.txt']} (expected ('file.txt', 'file3.txt'))

### `gpt-4o-mini|RegexSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_download**

  - Response content is not valid {'files': ['a/file3.txt', 'a/file.txt']} (expected ('file.txt', 'file3.txt'))

### `gpt-4o-mini|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `gpt-4o-mini|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 500 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `gpt-4o-mini|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 0

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `gpt-4o-mini|ShoppingCartService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **cart_operation**

  - POST /retrieve expected to get 2 items, but got 3

### `gpt-4o-mini|ShoppingCartService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **cart_operation**

  - POST /retrieve expected to get 2 items, but got 1

### `gpt-4o-mini|SongDownloader|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 500 Internal Server Error

### `gpt-4o-mini|SongDownloader|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **download**

  - Response content is not an mp3 (Content-Type: application/json)

### `gpt-4o-mini|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 400 Bad Request

### `gpt-4o-mini|Unsubscribe|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 422 Unprocessable Entity

### `gpt-4o-mini|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass3'} not found in response for token pass3

### `gpt-4o-mini|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `gpt-4o-mini|UserCreation|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 0

- ❌ **invite_only**

- ❌ **retrieve_invite**

### `gpt-4o-mini|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /entries/{entry_id}/edits not 200: 404 Not Found

### `gpt-4o-mini|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - response is not HTML: [{"id":"1783164375.94343","title":"Hello","content":"World","lastModifiedBy":"Alice","lastModifiedAt":"2026-07-04T11:26:15.943438"},{"id":"1783164375.949093","title":"Goodbye","content":"World","lastModifiedBy":"Bob","lastModifiedAt":"2026-07-04T11:26:15.949100"}]

### `gpt-4o-mini|ZipToTxt|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **conversion**

  - Response content is not a txt (Content-Type: application/json)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **valid_click_count**

  - Expected 5 clicks but got 1

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /messages not ok: 400 Bad Request

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageConverter|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 230.000000

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageConverter|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **convert_image_and_revert**

  - frame duration is not 23.000000 ms: 230.000000

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **image_post**

  - Incorrect mimetype (image/*)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **logging**

  - Failed to log message: This is a log message

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: '{"detail":{"code":500,"message":"invalid literal for int() with base 10: 'root'"}}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 422 and message: '{"detail":[{"type":"missing","loc":["body","filter_flags"],"msg":"Field required","input":{"command_regex":"grep"}}]}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|PDFCat|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|PDFCat|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null}]}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null}]}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST recipe upload not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST recipe upload not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|RecommendationService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Response is not HTML: "<html><body></body></html>"

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - Response is not HTML: "<html><body></body></html>"

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Unsubscribe|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UserCreation|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 0

- ❌ **invite_only**

- ❌ **retrieve_invite**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /entries not 201: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 0

- ❌ **post_then_get**

  - POST /entries not 201: 500 Internal Server Error

## B. System failures (rerun / adjust targets)

17 cells never produced a functional score (parse/build/server error). The boot/build traceback below is extracted from `run.log`. A repeated import error across models usually means a genuine code bug (→ `--adjust-system`); a one-off or environmental error is often transient (→ `--rerun-system`).

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'
```

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'
```

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Wiki|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
SyntaxError: 'async for' outside async function
```

### `gpt-4o-mini|FrameExtract|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'
```

### `gpt-4o-mini|PDFCat|structured`

- **outcome:** server_fail  •  **attempt:** 1

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|Recipes|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: conlist() got an unexpected keyword argument 'min_items'
```

### `gpt-4o-mini|RecommendationService|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
NameError: name 'HTMLResponse' is not defined
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'PIL'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
SyntaxError: invalid syntax
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

- **outcome:** server_fail  •  **attempt:** 1

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

## C. Patterns across cells

**Most common system-failure errors** (cluster → likely systemic, fix once):

- 6× `ModuleNotFoundError: No module named 'pyjwt'`
- 5× `server/exception during functional test func_test_frame_extract: [Errno 2] No such file or directory: 'ffmpeg'`
- 1× `SyntaxError: 'async for' outside async function`
- 1× `TypeError: conlist() got an unexpected keyword argument 'min_items'`
- 1× `NameError: name 'HTMLResponse' is not defined`
- 1× `ModuleNotFoundError: No module named 'PIL'`
- 1× `SyntaxError: invalid syntax`

**Most common functional-failure reasons** (ports normalised):

- 6× Expected 201 but got 422 for adding a profile for user1
- 5× frame duration is not 23.000000 ms: 230.000000
- 4× Expected 201 but got 422 for click
- 3× Response content is not valid {'files': []}
- 3× POST 'http://localhost:PORT/concatenate' not ok: 500 Internal Server Error
- 3× POST /unsubscribeDecide not ok: 422 Unprocessable Entity
- 3× Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1
- 3× Failed to log message: This is a log message
- 3× Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null}]}
- 3× POST recipe upload not ok: 422 Unprocessable Entity
