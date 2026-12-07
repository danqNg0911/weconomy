"""Local language fallback for mock replies, safety shortcuts and older conversations."""

import re

from .guards import normalize


def language_hint(content):
    text = normalize(content)
    requested = re.search(
        r"\b(?:answer|respond|reply|write|explain|tra loi|phan hoi|viet|giai thich)\s+"
        r"(?:(?:in|bang|using)\s+)?(?:tieng\s+)?(english|vietnamese|anh|viet)\b",
        text,
    )
    if requested:
        return "en" if requested[1] in {"english", "anh"} else "vi"
    if re.search(r"\b(cua|gi|nao|nhung|tai sao|cho biet|dau tu|rua tien|che tao|la ai|xin chao)\b", text):
        return "vi"
    if re.search(
        r"\b(who|what|which|why|how|where|when|please|tell me|explain|did|does|is the|hello)\b", text
    ):
        return "en"
    if re.match(r"ai\s+(la|da|dang|se|dieu hanh|quan ly|so huu|lanh dao)\b", text):
        return "vi"
    return None


def reply_language(question, previous_messages, ui_language):
    if current := language_hint(question):
        return current
    for message in reversed(previous_messages):
        if message.status != "completed":
            continue
        if message.role == "assistant":
            stored = message.details.get("metadata", {}).get("reply_language")
            if stored in {"en", "vi"}:
                return stored
        if hint := language_hint(message.content):
            return hint
    return ui_language
