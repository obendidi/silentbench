import re


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def truncate(text, width, marker="..."):
    if len(text) <= width:
        return text
    return text[: max(0, width - len(marker))] + marker


def title_case(text):
    return " ".join(word[:1].upper() + word[1:].lower() for word in text.split())
