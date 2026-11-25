"""Quote a value as an HCL string literal (import ids, resource addresses)."""

import json


def string(s: str) -> str:
    """A quoted HCL string; ${ and %{ escaped, so the value stays literal."""
    return json.dumps(s, ensure_ascii=False).replace("${", "$${").replace("%{", "%%{")
