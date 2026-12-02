from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from skill_extractor import DICTIONARY_PATH, load_skill_dictionary


def _normalize_term(term: str) -> str:
    return re.sub(r"\s+", " ", term.strip()).casefold()

def _without_environment_lists(text: str) -> str:
    """Drop labeled technology inventories; they name tools but do not show use."""
    kept_blocks = []
    for block in re.split(r"\n\s*\n", text):
        if re.match(
            r"\s*(?:environment|technical environment|technology stack|tech stack)\s*:",
            block,
            flags=re.IGNORECASE,
        ):
            continue
        kept_blocks.append(block)
    return "\n\n".join(kept_blocks)

def _contains_any_term(text: str, terms: Sequence[str]) -> bool:
    normalized_text = re.sub(r"\s+", " ", text)
    for term in terms:
        normalized_term = re.sub(r"\s+", " ", term.strip())
        if normalized_term:
            pattern = rf"(?<!\w){re.escape(normalized_term)}(?!\w)"
            if re.search(pattern, normalized_text, flags=re.IGNORECASE):
                return True
    return False

def _single_letter_skill_match(text: str, name: str) -> bool:
    normalized_text = re.sub(r"\s+", " ", text)
    patterns = {
        "c": r"(?<!\w)(?:ansi\s+c|c\s+(?:language|programming)|(?:programming|programmed|developed|coded|using|written)\s+(?:in\s+)?c)(?!\w)",
        "r": r"(?<!\w)(?:r\s+(?:language|programming)|(?:programming|programmed|developed|coded|using|written)\s+(?:in\s+)?r)(?!\w)",
    }
    pattern = patterns.get(name.casefold())
    return bool(pattern and re.search(pattern, normalized_text, re.IGNORECASE))

def classify_skills(
    skills: Sequence[str | Mapping[str, object]],
    sections: Mapping[str, str],
    dictionary_path: str | Path = DICTIONARY_PATH,
) -> dict[str, list[dict]]:

    if isinstance(skills, (str, bytes)) or not isinstance(skills, Sequence):
        raise TypeError("Skills must be a sequence of names or skill records.")
    if not isinstance(sections, Mapping):
        raise TypeError("Sections must be a mapping of section names to text.")

    evidence_text = {}
    for section_name in ("experience", "projects"):
        value = sections.get(section_name, "")
        if not isinstance(value, str):
            raise TypeError(f"The '{section_name}' section must be a string.")
        evidence_text[section_name] = _without_environment_lists(value)

    dictionary = load_skill_dictionary(dictionary_path)
    aliases_by_name: dict[str, list[str]] = {}
    alias_to_name: dict[str, str] = {}

    for category_skills in dictionary.values():
        for entry in category_skills:
            canonical_name = entry["name"]
            terms = [canonical_name, *[
                alias for alias in entry.get("aliases", [])
                if isinstance(alias, str) and alias.strip()
            ]]
            aliases_by_name[canonical_name.casefold()] = terms
            for term in terms:
                alias_to_name.setdefault(_normalize_term(term), canonical_name)

    result: dict[str, list[dict]] = {
        "verified": [],
        "needs_verification": [],
    }

    for item in skills:
        if isinstance(item, str):
            skill_record = {"name": item}
        elif isinstance(item, Mapping):
            skill_record = dict(item)
        else:
            raise TypeError("Each skill must be a name or a skill record.")

        name = skill_record.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Each skill must have a non-empty string 'name'.")

        canonical_name = alias_to_name.get(_normalize_term(name), name.strip())
        terms = aliases_by_name.get(canonical_name.casefold(), [name.strip()])
        is_single_letter = len(canonical_name.strip()) == 1
        if is_single_letter:
            terms = [term for term in terms if len(term.strip()) > 1]

        evidence_sections = [
            section_name
            for section_name, text in evidence_text.items()
            if _contains_any_term(text, terms)
            or (
                is_single_letter
                and _single_letter_skill_match(text, canonical_name)
            )
        ]
        classified_skill = {
            **skill_record,
            "evidence_sections": evidence_sections,
        }
        result["verified" if evidence_sections else "needs_verification"].append(
            classified_skill
        )

    return result
