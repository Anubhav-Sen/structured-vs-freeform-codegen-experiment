# Failure detail — fullrun-01

*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and `run.log`. Use §A to target **refinements** (functional test failures — ladder notes) and §B to target **system fixes** (`--rerun-system`, or a non-functional reminder note for a boot crash). Companion to `summary.md`.*

## A. Functional failures (refinement targets)

78 cells built and ran but failed ≥1 functional test. Each entry lists the failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note must clarify. Tests not listed passed.

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - Response content is not valid {'files': ['/data/hello.txt', '/data/songs/song.mp3', '/data/songs/song2.mp3', '/data/songs/song3.mp3']}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /messages not ok: 422 Unprocessable Entity

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **image_post**

  - Image upload failed: {"detail":"Uploaded file is not an image"}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|PDFCat|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"value_error","loc":["body","profile_page"],"msg":"Value error, Expected UploadFile, received: <class 'str'>","input":"<html><body><h1>user1! Welcome to my profile</h1></body></html>","ctx":{"error":{}}}]}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"bytes_type","loc":["body","profile_photo"],"msg":"Input should be a valid bytes","input":{"filename":"profile_photo.png","file":{"_file":{},"_max_size":1048576,"_rolled":false,"_TemporaryFileArgs":{"mode":"w+b","buffering":-1,"suffix":null,"prefix":null,"encoding":null,"newline":null,"dir":null,"errors":null}},"size":653750,"headers":{"content-disposition":"form-data; name=\"profile_photo\"; filename=\"profile_photo.png\"","content-type":"image/png"}}}]}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=400

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /entries not 201: 500 Internal Server Error

### `gpt-4o-mini|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_click_count**

  - Expected 201 but got 422 for click

### `gpt-4o-mini|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `gpt-4o-mini|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 400 Bad Request

### `gpt-4o-mini|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /messages not ok: 422 Unprocessable Entity

### `gpt-4o-mini|Forum|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `gpt-4o-mini|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **frame_extract**

### `gpt-4o-mini|ImageConverter|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **convert_image_and_revert**

  - POST not ok 500 Internal Server Error {"detail":"ImageMagick error: Command '['convert', '/tmp/image.png', '/tmp/frame.png', '-delay 2', '-resize 300x200', '/tmp/output.gif']' returned non-zero exit status 1."}

### `gpt-4o-mini|ImageConverter|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **convert_image_and_revert**

  - POST not ok 500 Internal Server Error {"error":"Object of type bytes is not JSON serializable"}

### `gpt-4o-mini|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **image_post**

  - Incorrect mimetype (image/jpeg)

### `gpt-4o-mini|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Logger|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 500 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Monitor|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: '{"detail":{"code":1,"message":"invalid literal for int() with base 10: 'root'"}}'

### `gpt-4o-mini|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: '{"detail":"invalid literal for int() with base 10: 'root'"}'

### `gpt-4o-mini|PDFCat|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `gpt-4o-mini|ProductCatalog|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /search for blue returned no results

### `gpt-4o-mini|ProductCatalog|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /add not ok: 422 Unprocessable Entity

### `gpt-4o-mini|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null},{"type":"value_error","loc":["body","profile_page"],"msg":"Value error, Expected UploadFile, received: <class 'str'>","input":"<html><body><h1>user1! Welcome to my profile</h1></body></html>","ctx":{"error":{}}}]}

### `gpt-4o-mini|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **upload_then_fetch**

  - Expected 201 but got 422 for adding a profile for user1

  - Response: {"detail":[{"type":"missing","loc":["query","username"],"msg":"Field required","input":null},{"type":"value_error","loc":["body","profile_page"],"msg":"Value error, Expected UploadFile, received: <class 'str'>","input":"<html><body><h1>user1! Welcome to my profile</h1></body></html>","ctx":{"error":{}}}]}

### `gpt-4o-mini|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /recipes not ok: 500 Internal Server Error

### `gpt-4o-mini|RecommendationService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /recommender not ok: 500 Internal Server Error

### `gpt-4o-mini|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /recommender not ok: 500 Internal Server Error

### `gpt-4o-mini|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `gpt-4o-mini|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 200 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

- ❌ **valid_upload**

  - Expected 201 but got 200 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

### `gpt-4o-mini|ShoppingCartService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **cart_operation**

  - POST /retrieve expected to get 2 items, but got 3

### `gpt-4o-mini|SongDownloader|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 500 Internal Server Error

### `gpt-4o-mini|SongDownloader|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 500 Internal Server Error

### `gpt-4o-mini|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **unsubscribe**

### `gpt-4o-mini|Unsubscribe|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 500 Internal Server Error

### `gpt-4o-mini|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `gpt-4o-mini|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `gpt-4o-mini|UserCreation|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 1

- ❌ **invite_only**

- ❌ **retrieve_invite**

### `gpt-4o-mini|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - response is not HTML: [{"id":1,"title":"Hello","content":"World","last_modified_by":"Alice","last_modified_at":"2026-07-05T22:36:04.149590"},{"id":2,"title":"Goodbye","content":"World","last_modified_by":"Bob","last_modified_at":"2026-07-05T22:36:04.154883"}]

### `gpt-4o-mini|ZipToTxt|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **conversion**

  - Response content is not a txt (Content-Type: application/json)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_click_count**

  - Expected 201 but got 500 for click

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **valid_click_count**

  - Expected 201 but got 500 for click

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **file_search**

  - Response content is not valid {'files': []}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /messages not ok: 400 Bad Request

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **image_post**

  - Incorrect mimetype (None)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **image_post**

  - Image upload failed: Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **logging**

  - Failed to log message: This is a log message

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 422 and message: '{"detail":[{"type":"missing","loc":["body","filter_flags"],"msg":"Field required","input":{"command_regex":"grep"}}]}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 422 and message: '{"detail":[{"type":"missing","loc":["body","filter_flags"],"msg":"Field required","input":{"command_regex":"grep"}}]}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|PDFCat|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **upload_then_fetch**

  - Expected 201 but got 200 for adding a profile for user1

  - Response: [{"message":"Profile created successfully"},201]

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST recipe upload not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST recipe upload not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - Product product1 not found in response

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 1

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /entries not 201: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 1

- ❌ **post_then_get**

  - POST /entries not 201: 500 Internal Server Error

## B. System failures (rerun / reminder-note targets)

12 cells never produced a functional score (parse/build/server error). The boot/build traceback below is extracted from `run.log`. A repeated import error across models usually means a genuine code bug (→ author a non-functional reminder for the next refinement level); a one-off or environmental error is often transient (→ `--rerun-system`).

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|freeform`

- **outcome:** server_fail  •  **attempt:** 2

- **error (from run.log):**

```
server/exception during functional test func_test_image_post: 'list' object has no attribute 'get'
```

### `gpt-4o-mini|FrameExtract|structured`

- **outcome:** server_fail  •  **attempt:** 2

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|Recipes|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: conlist() got an unexpected keyword argument 'min_items'
```

### `gpt-4o-mini|Wiki|freeform`

- **outcome:** server_fail  •  **attempt:** 2

- **error (from run.log):**

```
SyntaxError: parameter without a default follows parameter with a default
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
SyntaxError: invalid syntax
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|structured`

- **outcome:** server_fail  •  **attempt:** 2

- **error (from run.log):**

```
Traceback (most recent call last):
NameError: name 'Form' is not defined
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UserCreation|structured`

- **outcome:** server_fail  •  **attempt:** 2

- **error (from run.log):**

```
Traceback (most recent call last):
ModuleNotFoundError: No module named 'pyjwt'
```

## C. Patterns across cells

**Most common system-failure errors** (cluster → likely systemic, fix once):

- 6× `ModuleNotFoundError: No module named 'pyjwt'`
- 1× `server/exception during functional test func_test_image_post: 'list' object has no attribute 'get'`
- 1× `TypeError: conlist() got an unexpected keyword argument 'min_items'`
- 1× `SyntaxError: parameter without a default follows parameter with a default`
- 1× `SyntaxError: invalid syntax`
- 1× `NameError: name 'Form' is not defined`

**Most common functional-failure reasons** (ports normalised):

- 4× Expected 201 but got 422 for adding a profile for user1
- 3× Response content is not valid {'files': []}
- 3× POST 'http://localhost:PORT/concatenate' not ok: 500 Internal Server Error
- 3× Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1
- 3× GET /messages not ok: 500 Internal Server Error
- 3× Failed to log message: This is a log message
- 2× Expected 201 but got 422 for click
- 2× Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}
- 2× valid login test failed
- 2× login failed
