"""
Input parser & validator.
Ensures the input contains valid Python source code with at least one function definition.
"""

import ast
import re
from typing import Tuple


# Error constant
OUT_OF_SCOPE_ERROR = "Error: This tool only generates unit tests for functions."


def _is_source_code(text: str) -> bool:
    """Return True if `text` can be parsed as valid Python source."""
    try:
        ast.parse(text)
        return True
    except SyntaxError:
        return False


def _contains_function(text: str) -> bool:
    """Return True if `text` contains at least one `def` statement."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    return any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
               for node in ast.walk(tree))


def _extract_function_name(text: str) -> str:
    """Return the name of the first function found in `text`."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return "unknown"
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return node.name
    return "unknown"


def _looks_like_chat(text: str) -> bool:
    """Heuristic: detect if the user is chatting instead of providing code."""
    chat_patterns = [
        r"(?i)^(hi|hello|hey|what|who|how|why|can you|please|tell me|explain)",
        r"(?i)(write me|help me|generate|create).*(?!def\s)",
        r"(?i)^(thanks|thank you|ok|okay|sure|yes|no)\s*$",
    ]
    stripped = text.strip()
    # very short input with no `def` keyword is likely chat
    if len(stripped) < 30 and "def " not in stripped:
        return True
    for pattern in chat_patterns:
        if re.match(pattern, stripped):
            return True
    return False


def validate_input(source: str) -> Tuple[bool, str]:
    """
    Validate that `source` is Python code containing a function.

    Returns
    -------
    (is_valid, message)
        is_valid : True  → source is acceptable; `message` is the function name.
        is_valid : False → source is rejected;   `message` is the error string.
    """
    if not source or not source.strip():
        return False, OUT_OF_SCOPE_ERROR

    if _looks_like_chat(source):
        return False, OUT_OF_SCOPE_ERROR

    if not _is_source_code(source):
        return False, OUT_OF_SCOPE_ERROR

    if not _contains_function(source):
        return False, OUT_OF_SCOPE_ERROR

    func_name = _extract_function_name(source)
    return True, func_name
