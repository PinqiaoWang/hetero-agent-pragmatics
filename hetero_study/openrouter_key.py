"""Make Study 2's repository-local credential available to the shared backend."""

import os

from providers import _env_key


def configure_openrouter_key() -> None:
    try:
        key = _env_key("OPENROUTER_API_KEY", "OPENROUTER_KEYS")
    except RuntimeError:
        # Keep the shared backend's existing fallback locations.
        return
    os.environ["OPENROUTER_API_KEY"] = key
