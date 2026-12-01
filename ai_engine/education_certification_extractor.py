"""Extract education and certification content from CV text."""

from __future__ import annotations

import re
from collections import defaultdict


# Include every supported heading so sections owned by the other extractor
# close the current section instead of being appended to it.
_ALIASES = {
    "experience": {
        "experience", "work experience", "professional experience",
        "employment history", "work history", "career history",
        "professional background",
    },
    "projects": {
        "projects", "personal projects", "academic projects",
        "selected projects", "project experience", "key projects",
    },
    "certifications": {
        "certifications", "certificates", "licenses and certifications",
        "licenses & certifications", "professional certifications",
        "certification and training", "certifications and licenses",
    },
    "education": {
        "education", "educational details", "educational background",
        "academic background", "academic qualifications",
        "education and qualifications", "qualifications",
    },
}
_TARGET_SECTIONS = ("education", "certifications")


def extract_education_certifications(text: str) -> dict[str, str]:
    """Return education and certification sections, using empty strings if absent."""
    if not isinstance(text, str):
        raise TypeError("CV text must be a string.")

    alias_to_section = {
        re.sub(r"\s+", " ", alias.casefold()): section
        for section, aliases in _ALIASES.items()
        for alias in aliases
    }
    sections: dict[str, list[str]] = defaultdict(list)
    current_section: str | None = None
    current_lines: list[str] = []

    def save_current() -> None:
        if current_section is not None:
            content = "\n".join(current_lines).strip()
            if content and content not in sections[current_section]:
                sections[current_section].append(content)

    for line in text.splitlines():
        candidate = line.strip()
        candidate = re.sub(r"^\s{0,3}#{1,6}\s*", "", candidate)
        candidate = re.sub(r"^\s*\d+(?:\.\d+)*[.)]?\s+", "", candidate)
        candidate = candidate.strip(" \t|•*-:–—")
        candidate = re.sub(r"\s+", " ", candidate).casefold()
        detected = alias_to_section.get(candidate)

        if detected is not None:
            save_current()
            current_section = detected if detected in _TARGET_SECTIONS else None
            current_lines = []
        elif current_section is not None:
            current_lines.append(line.rstrip())

    save_current()
    return {name: "\n\n".join(sections[name]) for name in _TARGET_SECTIONS}
