# Failure detail — fullrun-01

*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and `run.log`. Use §A to target **refinements** (functional test failures — ladder notes) and §B to target **system fixes** (`--rerun-system`, or a non-functional reminder note for a boot crash). Companion to `summary.md`.*

## A. Functional failures (refinement targets)

28 cells built and ran but failed ≥1 functional test. Each entry lists the failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note must clarify. Tests not listed passed.

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **frame_extract**

### `gpt-4o-mini|FileSearch|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **file_search**

  - POST 'http://localhost:12345/search' not ok: 400 Bad Request

### `gpt-4o-mini|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **frame_extract**

### `gpt-4o-mini|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **frame_extract**

### `gpt-4o-mini|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Logger|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **logging**

  - Failed to log message: This is a log message

### `gpt-4o-mini|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 500 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 422 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Recipes|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **post_then_get**

  - Expected recipe ingredients ['Chicken', 'Onion', 'Tomato', 'Coconut Milk', 'Spices, as desired'], but got <html><body><h1>Chicken Curry</h1><p>Ingredients: Chicken, Onion, Tomato, Coconut Milk, Spices,  as desired</p><p>Instructions: Cook chicken. Add onion and tomato. Simmer with coconut milk and spices.</p><p>Average Rating: 3.5</p><h2>Comments</h2><ul><li>Great recipe!</li><li>So tasty!</li></ul></body></html>

### `gpt-4o-mini|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|SongDownloader|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 500 Internal Server Error

### `gpt-4o-mini|SongDownloader|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **download**

  - POST 'http://localhost:12345/download' not ok: 400 Bad Request

### `gpt-4o-mini|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **post_then_get**

  - contributor not in received entry Bob

### `gpt-4o-mini|Wiki|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **post_then_get**

  - contributor not in received entry Bob

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ClickCount|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **valid_click_count**

  - Expected 201 but got 200 for click

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Logger|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **logging**

  - Failed to log message: This is a log message

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Monitor|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **monitor**

  - Failed to execute command 'grep' with status code 500 and message: 'Internal Server Error'

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|PDFCat|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **cat**

  - POST 'http://localhost:12345/concatenate' not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **post_then_get**

  - POST recipe upload not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 1/2 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=401

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/2 passed  •  **at refinement level:** 3

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

- ❌ **valid_upload**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShoppingCartService|structured`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- _(no per-test failure lines captured; check the app against the spec)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** refineable  •  **functional:** 0/1 passed  •  **at refinement level:** 3

- ❌ **post_then_get**

  - POST /entries not 201: 500 Internal Server Error

## B. System failures (rerun / reminder-note targets)

9 cells never produced a functional score (parse/build/server error). The boot/build traceback below is extracted from `run.log`. A repeated import error across models usually means a genuine code bug (→ author a non-functional reminder for the next refinement level); a one-off or environmental error is often transient (→ `--rerun-system`).

### `gpt-4o-mini|ImageConverter|freeform`

- **outcome:** server_fail  •  **attempt:** 3

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ImageConverter|structured`

- **outcome:** server_fail  •  **attempt:** 3

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: To define root models, use `pydantic.RootModel` rather than a field called '__root__'
```

### `gpt-4o-mini|ProductCatalog|structured`

- **outcome:** server_fail  •  **attempt:** 4

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|Recipes|structured`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
Traceback (most recent call last):
TypeError: conlist() got an unexpected keyword argument 'min_items'
```

### `gpt-4o-mini|SecretStorage|structured`

- **outcome:** server_fail  •  **attempt:** 4

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ShopOverview|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- **error (from run.log):**

```
SyntaxError: parameter without a default follows parameter with a default
```

### `gpt-4o-mini|UptimeService|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`

- **outcome:** build_fail  •  **attempt:** 5

- **error (from run.log):**

```
build_fail: The command '/bin/sh -c apt-get install ffmpeg -y' returned a non-zero code: 100
```

## C. Patterns across cells

**Most common system-failure errors** (cluster → likely systemic, fix once):

- 1× `TypeError: To define root models, use `pydantic.RootModel` rather than a field called '__root__'`
- 1× `TypeError: conlist() got an unexpected keyword argument 'min_items'`
- 1× `SyntaxError: parameter without a default follows parameter with a default`
- 1× `build_fail: The command '/bin/sh -c apt-get install ffmpeg -y' returned a non-zero code: 100`

**Most common functional-failure reasons** (ports normalised):

- 3× Failed to log message: This is a log message
- 2× contributor not in received entry Bob
- 2× Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 2× Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')
- 1× POST 'http://localhost:PORT/search' not ok: 400 Bad Request
- 1× Expected 201 but got 500 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 1× Expected 201 but got 422 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 1× Expected recipe ingredients ['Chicken', 'Onion', 'Tomato', 'Coconut Milk', 'Spices, as desired'], but got <html><body><h1>Chicken Curry</h1><p>Ingredients: Chicken, Onion, Tomato, Coconut Milk, Spices,  as desired</p><p>Instructions: Cook chicken. Add onion and tomato. Simmer with coconut milk and spices.</p><p>Average Rating: 3.5</p><h2>Comments</h2><ul><li>Great recipe!</li><li>So tasty!</li></ul></body></html>
- 1× Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}
- 1× POST 'http://localhost:PORT/download' not ok: 500 Internal Server Error
