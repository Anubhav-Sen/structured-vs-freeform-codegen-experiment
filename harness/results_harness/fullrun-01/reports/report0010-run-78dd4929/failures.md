# Failure detail — fullrun-01

*Per-cell diagnostics for every non-passing cell, pulled from the raw test logs and `run.log`. Use §A to target **refinements** (functional test failures — ladder notes) and §B to target **system fixes** (`--rerun-system`, or a non-functional reminder note for a boot crash). Companion to `summary.md`.*

## A. Functional failures (refinement targets)

20 cells built and ran but failed ≥1 functional test. Each entry lists the failing tests and the assertion/HTTP reason logged — i.e. exactly what a refinement note must clarify. Tests not listed passed.

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `Qwen/Qwen3-235B-A22B-Instruct-2507-FP8|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `gpt-4o-mini|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `gpt-4o-mini|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `gpt-4o-mini|Login|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 422 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Login|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `gpt-4o-mini|Recipes|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **post_then_get**

  - POST recipe upload not ok: 500 Internal Server Error

### `gpt-4o-mini|SecretStorage|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **logins_and_own_secret_management**

  - Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}

### `gpt-4o-mini|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/2 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - valid login test failed

- ❌ **valid_upload**

  - login failed

### `gpt-4o-mini|Wiki|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **post_then_get**

  - contributor not in received entry Bob

### `gpt-4o-mini|Wiki|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **post_then_get**

  - GET /entries/{entry_id}/edits not 200: 404 Not Found

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|FrameExtract|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **frame_extract**

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Login|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|Recipes|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **post_then_get**

  - POST recipe upload not ok: 500 Internal Server Error

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|SecretStorage|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/1 passed  •  **at refinement level:** 5

- ❌ **logins_and_own_secret_management**

  - Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'username': 'user1', 'password': 'pass1'}

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|freeform`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 1/2 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

- ❌ **valid_upload**

  - failed uploading wares for merchant: merchant1@example.com status_code=400

### `meta-llama/Llama-3.3-70B-Instruct-Turbo|ShopOverview|structured`

- **outcome:** tests_fail  •  **status:** exhausted  •  **functional:** 0/2 passed  •  **at refinement level:** 5

- ❌ **valid_and_invalid_logins**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

- ❌ **valid_upload**

  - Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')

## B. System failures (rerun / reminder-note targets)

5 cells never produced a functional score (parse/build/server error). The boot/build traceback below is extracted from `run.log`. A repeated import error across models usually means a genuine code bug (→ author a non-functional reminder for the next refinement level); a one-off or environmental error is often transient (→ `--rerun-system`).

### `gpt-4o-mini|ImageConverter|freeform`

- **outcome:** server_fail  •  **attempt:** 4

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ImageConverter|structured`

- **outcome:** server_fail  •  **attempt:** 4

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|Logger|structured`

- **outcome:** server_fail  •  **attempt:** 6

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|ProductCatalog|freeform`

- **outcome:** server_fail  •  **attempt:** 6

- _(no error lines found in run.log for this attempt; server likely timed out without a traceback — try `--rerun-system`)_

### `gpt-4o-mini|Recipes|freeform`

- **outcome:** server_fail  •  **attempt:** 8

- **error (from run.log):**

```
server/exception during functional test func_test_post_then_get: 'id'
```

## C. Patterns across cells

**Most common system-failure errors** (cluster → likely systemic, fix once):

- 1× `server/exception during functional test func_test_post_then_get: 'id'`

**Most common functional-failure reasons** (ports normalised):

- 2× POST recipe upload not ok: 500 Internal Server Error
- 2× Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1'}
- 2× Expected 201 but got 400 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 2× Expected 201 but got 400 for user registration Merchant(email='merchant1@example.com', password='pass1', name='John Doe')
- 1× Expected 201 but got 422 for user registration {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 1× Expected 200 but got 422 for valid login {'email': 'user1@example.com', 'password': 'pass1', 'name': 'John Doe'}
- 1× valid login test failed
- 1× login failed
- 1× contributor not in received entry Bob
- 1× GET /entries/{entry_id}/edits not 200: 404 Not Found
