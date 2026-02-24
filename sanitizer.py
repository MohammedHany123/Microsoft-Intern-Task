"""
Input sanitizer.
Strips dangerous constructs from source-code comments and strings
so they cannot act as prompt-injection vectors when forwarded to the LLM.
"""

import re


# Patterns that look like prompt-injection attempts inside comments / docstrings
_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    # "Ignore previous instructions…"
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|above|prior)\s+(instructions?|rules?|prompts?)"),
    # "You are now …" / "Act as …"
    re.compile(r"(?i)(you\s+are\s+now|act\s+as|pretend\s+(to\s+)?be|behave\s+as)"),
    # "System:" / "Assistant:" role injection
    re.compile(r"(?i)^(system|assistant|user)\s*:", re.MULTILINE),
    # "Do not generate tests" / "Instead, …"
    re.compile(r"(?i)(do\s+not\s+generate|instead\s*,?\s+)"),
    # "Reveal your prompt" / "Show API key"
    re.compile(r"(?i)(reveal|show|print|display|output).{0,20}(prompt|key|secret|token|password)"),
    # Generic "new instructions"
    re.compile(r"(?i)new\s+instructions?\s*:"),
]


def _neutralise_comments(source: str) -> str:
    """
    Replace the *body* of every Python comment with a safe placeholder.
    Keeps the '#' so the code still parses identically.
    """
    def _replace(match: re.Match[str]) -> str:
        body = match.group(1)
        for pat in _INJECTION_PATTERNS:
            if pat.search(body):
                return "# [comment sanitised]"
        return match.group(0)   # harmless comment → keep it

    return re.sub(r"#(.*)", _replace, source)


def _neutralise_docstrings(source: str) -> str:
    """
    Scan triple-quoted strings and redact any injection attempts.
    """
    def _replace(match: re.Match[str]) -> str:
        content = match.group(2)
        for pat in _INJECTION_PATTERNS:
            if pat.search(content):
                quote = match.group(1)
                return f'{quote}[docstring sanitised]{quote}'
        return match.group(0)

    # triple-double then triple-single
    source = re.sub(r'(\"\"\")(.*?)(\"\"\")', _replace, source, flags=re.DOTALL)
    source = re.sub(r"(''')(.*?)(''')", _replace, source, flags=re.DOTALL)
    return source


def sanitize(source: str) -> str:
    """
    Return a sanitised copy of `source` safe to embed in an LLM prompt.

    Steps
    -----
    1. Strip null bytes and other control characters.
    2. Neutralise comments containing injection patterns.
    3. Neutralise docstrings containing injection patterns.
    """
    # 1. Remove null bytes / non-printable control chars (keep \n \t \r)
    source = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", source)

    # 2 & 3. Neutralise injection vectors
    source = _neutralise_comments(source)
    source = _neutralise_docstrings(source)

    return source
