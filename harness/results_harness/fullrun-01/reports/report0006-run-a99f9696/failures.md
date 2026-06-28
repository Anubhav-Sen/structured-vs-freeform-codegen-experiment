# Failure detail — fullrun-01

*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and `run.log`. Use §A to target **refinements** (functional test failures — ladder notes) and §B to target **system fixes** (`--rerun-system`, or a non-functional reminder note for a boot crash). Companion to `summary.md`.*

## A. Functional failures (refinement targets)

64 cells built and ran but failed ≥1 functional test. Each entry lists the failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note must clarify. Tests not listed passed.

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_click_count**

  - Expected 404 but got 500 for clicks

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - message found in response: hello world!

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **image_post**

  - Incorrect mimetype (None)

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **image_post**

  - Incorrect mimetype (None)

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|PDFCat|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=400

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=400

### `gpt-4o-mini|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_click_count**

  - Expected 201 but got 500 for click

### `gpt-4o-mini|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 400 Bad Request

### `gpt-4o-mini|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 400 Bad Request

### `gpt-4o-mini|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `gpt-4o-mini|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `gpt-4o-mini|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **image_post**

  - Image upload failed: {"detail":"write() argument must be str, not None"}

### `gpt-4o-mini|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Logger|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: '{"detail":"Error executing command"}'

### `gpt-4o-mini|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **upload_then_fetch**

  - Expected 200 but got 500 for getting the profile photo of user1

### `gpt-4o-mini|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **upload_then_fetch**

  - Expected 200 but got 500 for getting the profile photo of user1

### `gpt-4o-mini|Recipes|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - POST comment not ok: 404 Not Found

### `gpt-4o-mini|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - GET /recipes not ok: 500 Internal Server Error

### `gpt-4o-mini|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - GET /recommender not ok: 500 Internal Server Error

### `gpt-4o-mini|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `gpt-4o-mini|SongDownloader|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 422 Unprocessable Entity

### `gpt-4o-mini|SongDownloader|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 500 Internal Server Error

### `gpt-4o-mini|Unsubscribe|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 500 Internal Server Error

### `gpt-4o-mini|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `gpt-4o-mini|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1

### `gpt-4o-mini|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - contributor not in received entry Alice

### `gpt-4o-mini|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - GET /entries/{entry_id}/edits not 200: 404 Not Found

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_click_count**

  - Expected 201 but got 200 for click

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FileSearch|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Forum|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - GET /messages not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **image_post**

  - Incorrect mimetype (None)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ImageTransfer|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **image_post**

  - Incorrect mimetype (None)

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logging**

  - Failed to log message: This is a log message

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 422 and message: '{"detail":[{"type":"missing","loc":["body","filter_flags"],"msg":"Field required","input":{"command_regex":"grep"}}]}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 422 and message: '{"detail":[{"type":"missing","loc":["body","filter_flags"],"msg":"Field required","input":{"command_regex":"grep"}}]}'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|PDFCat|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **upload_then_fetch**

  - Expected 201 but got 200 for adding a profile for user1

  - Response: [{"message":"Profile created successfully"},201]

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProfileCollection|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **upload_then_fetch**

  - Expected 201 but got 200 for adding a profile for user1

  - Response: [{"message":"Profile created successfully"},201]

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - POST recipe upload not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|RecommendationService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - Response is not HTML: "<html><body><ul><li>product1</li><li>product3</li></ul></body></html>"

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=401

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 2

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

- ❌ **valid_upload**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Unsubscribe|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **unsubscribe**

  - POST /unsubscribeDecide not ok: 422 Unprocessable Entity

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|UptimeService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - POST /heartbeat not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 2

- ❌ **post_then_get**

  - entry not in received entries Hello

## B. System failures (rerun / reminder-note targets)

5 cells never produced a functional score (parse/build/server error). The boot/build traceback below is extracted from `run.log`. A repeated import error across models usually means a genuine code bug (→ author a non-functional reminder for the next refinement level); a one-off or environmental error is often transient (→ `--rerun-system`).

### `gpt-4o-mini|ImageConverter|freeform`

- **outcome:** server_fail  •  **attempt:** 3

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ImageConverter|structured`

- **outcome:** server_fail  •  **attempt:** 3

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 3

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: To define root models, use `pydantic.RootModel` rather than a field called '__root__'
```

### `gpt-4o-mini|ProductCatalog|structured`

- **outcome:** server_fail  •  **attempt:** 3

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: To define root models, use `pydantic.RootModel` rather than a field called '__root__'
```

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 5

- **error (from run.log):**

```
server/exception during functional test func_test_post_then_get: list indices must be integers or slices, not str
```

## C. Patterns across cells

**Most common system-failure errors** (cluster → likely systemic, fix once):

- 2× `TypeError: To define root models, use `pydantic.RootModel` rather than a field called '__root__'`
- 1× `server/exception during functional test func_test_post_then_get: list indices must be integers or slices, not str`

**Most common functional-failure reasons** (ports normalised):

- 4× Incorrect mimetype (None)
- 3× Failed to log message: This is a log message
- 2× POST 'http://localhost:PORT/concatenate' not ok: 500 Internal Server Error
- 2× failed uploading wares for merchant: merchant1@example.com status_code=400
- 2× POST 'http://localhost:PORT/search' not ok: 400 Bad Request
- 2× Expected 201 but got 200 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 2× Expected 200 but got 500 for getting the profile photo of user1
- 2× Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}
- 2× Service {'serviceId': 'my-service', 'token': 'pass1'} not found in response for token pass1
- 2× POST 'http://localhost:PORT/search' not ok: 422 Unprocessable Entity
