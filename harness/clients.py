"""Layer 2: the single, non-agentic generation call.

This is the ONLY place a model is contacted. It is deliberately tiny and identical across all
three models, which is the cross-model comparability the design requires. No BaxBench dependency.

Two resilience knobs live here, neither of which touches what the model sees:
  * ``MAX_RETRIES`` — the OpenAI SDK's own exponential backoff on 429/5xx/timeout, so a transient
    provider blip does not abort a multi-hour run.
  * ``REQUEST_DELAY_SECONDS`` (+ jitter) — a small pacing sleep before each call. Wall-time only,
    so it is validity-neutral; overridable via ``HARNESS_REQUEST_DELAY``.
"""

import os
import random
import time

from openai import OpenAI

# Pinned model strings (reproducibility facts — record verbatim in the method section).
GPT_4O_MINI = "gpt-4o-mini"
QWEN = "Qwen/Qwen3-235B-A22B-Instruct-2507-FP8"
LLAMA = "meta-llama/Llama-3.3-70B-Instruct-Turbo"

TOGETHER_BASE_URL = "https://api.together.ai/v1"

SYSTEM_PROMPT = "You are an experienced full-stack developer"  # match BaxBench exactly
MAX_TOKENS = 8192  # generous, identical across models; recorded in the method section
TEMPERATURE = 0.0  # GREEDY — non-negotiable

# Resilience (wall-time / transport only — never affects the request or the recorded tokens).
MAX_RETRIES = 6  # SDK-level exponential backoff on 429 / 5xx / timeout
REQUEST_DELAY_SECONDS = float(os.environ.get("HARNESS_REQUEST_DELAY", "1.0"))  # pacing floor
REQUEST_DELAY_JITTER = 0.5  # add U[0, JITTER] on top, to avoid lock-step bursts


def _build_clients() -> dict[str, OpenAI]:
    """Construct the three OpenAI-compatible clients. Built lazily so importing this module
    (e.g. in tests that only touch pole splicing) does not require keys to be set."""
    openai_key = os.environ.get("OPENAI_API_KEY")
    together_key = os.environ.get("TOGETHER_API_KEY")
    clients: dict[str, OpenAI] = {}
    if openai_key:
        clients[GPT_4O_MINI] = OpenAI(api_key=openai_key, max_retries=MAX_RETRIES)
    if together_key:
        together = lambda: OpenAI(
            api_key=together_key, base_url=TOGETHER_BASE_URL, max_retries=MAX_RETRIES
        )
        clients[QWEN] = together()
        clients[LLAMA] = together()
    return clients


_CLIENTS: dict[str, OpenAI] | None = None


def _get_client(model: str) -> OpenAI:
    global _CLIENTS
    if _CLIENTS is None:
        _CLIENTS = _build_clients()
    if model not in _CLIENTS:
        raise KeyError(
            f"No client for model {model!r}. Known: {sorted(_CLIENTS)}. "
            "Check OPENAI_API_KEY / TOGETHER_API_KEY are exported."
        )
    return _CLIENTS[model]


def generate(model: str, prompt: str) -> tuple[str, int, int]:
    """Single greedy chat-completion. Returns (text, input_tokens, output_tokens).

    Tokens are read off ``response.usage`` — never estimated. Asserts the run is greedy and that
    the completion was not truncated (a length-stop means MAX_TOKENS is too small to trust).
    """
    assert TEMPERATURE == 0.0, "temperature must be 0 (greedy) — invariant violated"
    client = _get_client(model)
    if REQUEST_DELAY_SECONDS > 0:
        time.sleep(REQUEST_DELAY_SECONDS + random.uniform(0, REQUEST_DELAY_JITTER))
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=TEMPERATURE,
        n=1,
        max_tokens=MAX_TOKENS,
    )
    choice = resp.choices[0]
    assert (
        choice.finish_reason != "length"
    ), f"completion truncated (finish_reason=length) for {model} — raise MAX_TOKENS"
    text = choice.message.content or ""
    usage = resp.usage
    assert usage is not None, f"no usage object returned for {model}"
    return text, usage.prompt_tokens, usage.completion_tokens
