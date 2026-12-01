"""Check public résumé source for direct contact details."""
import base64
import html
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote


EMAIL = re.compile(r"(?<![\w.+-])[a-z0-9][a-z0-9._%+\-]*@[a-z0-9-]+(?:\.[a-z0-9-]+)+", re.I)
PHONE = re.compile(r"(?<![\w#])(?:\+?1[ .()-]*)?(?:\(\s*[2-9]\d{2}\s*\)|[2-9]\d{2})[ .-]*[2-9]\d{2}[ .-]*\d{4}(?![\w])")
DIRECT_LINK = re.compile(r"\b(?:mailto|tel)\s*:", re.I)
ESCAPE = re.compile(r"\\(?:u([\da-f]{4})|x([\da-f]{2}))", re.I)
ENCODED = re.compile(r"(?<![A-Za-z0-9_+/\-])[A-Za-z0-9_+/\-]{16,}={0,2}(?![A-Za-z0-9_+/\-])")
CFEMAIL = re.compile(r'''(?:data-cfemail\s*=\s*["']|/email-protection#)([\da-f]{12,})''', re.I)
SOURCE_SUFFIXES = {".html", ".htm", ".md", ".txt", ".css", ".js", ".json", ".svg", ".xml", ".yml", ".yaml"}


def normalize(text):
    for _ in range(4):
        decoded = ESCAPE.sub(lambda match: chr(int(match[1] or match[2], 16)), unquote(html.unescape(text)))
        if decoded == text:
            break
        text = decoded
    return text


def decoded_chunks(text):
    text = normalize(text)
    yield text
    for match in CFEMAIL.finditer(text):
        try:
            content = bytes.fromhex(match[1])
            yield bytes(byte ^ content[0] for byte in content[1:]).decode()
        except (ValueError, UnicodeError):
            continue
    for match in ENCODED.finditer(text):
        encoded = match[0]
        try:
            content = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)).decode()
        except (ValueError, UnicodeError):
            continue
        if all(char.isprintable() or char in "\r\n\t" for char in content):
            yield normalize(content)


def violations(text):
    found = set()
    for chunk in decoded_chunks(text):
        # Ignore invisible markup between pieces of a visible contact value.
        visible = re.sub(r"<[^>]*>", "", chunk)
        for label, pattern in (("email address", EMAIL), ("phone number", PHONE),
                               ("direct contact link", DIRECT_LINK)):
            if pattern.search(chunk) or pattern.search(visible):
                found.add(label)
    return sorted(found)


def main():
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "index.html", "Resume"])
    failed = False
    for entry in paths.decode("utf-8").split("\0"):
        if not entry:
            continue
        path = Path(entry)
        if path.suffix.casefold() not in SOURCE_SUFFIXES:
            continue
        found = violations(path.read_text(encoding="utf-8-sig"))
        if found:
            display = DIRECT_LINK.sub("[link]", PHONE.sub("[phone]", EMAIL.sub("[email]", path.as_posix())))
            print(f"{display} contains {', '.join(found)}")
            failed = True
    if not failed:
        print("Public résumé contact check passed.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
