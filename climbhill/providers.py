"""Compatibility import for provider capabilities now owned by Toolshed."""

import sys

try:
    from toolshed import research_providers as _providers
except ImportError as exc:
    raise ImportError(
        "Install the sibling Toolshed packages/cli-py in this environment for research providers."
    ) from exc
sys.modules[__name__] = _providers
