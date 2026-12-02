import json
import re
from pathlib import Path


DICTIONARY_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "skill_dictionary.json"
)


def load_skill_dictionary(dictionary_path: str | Path = DICTIONARY_PATH) -> dict:
    """Load and validate the skill dictionary JSON file."""
    path = Path(dictionary_path)
    if not path.exists():
        raise FileNotFoundError(f"Skill dictionary not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        dictionary = json.load(file)

    if not isinstance(dictionary, dict):
        raise ValueError("Skill dictionary must contain a JSON object.")

    for category, skills in dictionary.items():
        if not isinstance(skills, list):
            raise ValueError(f"Category '{category}' must contain a list.")
        for skill in skills:
            if not isinstance(skill, dict) or not isinstance(skill.get("name"), str):
                raise ValueError(f"Invalid skill entry in category '{category}'.")
            if not isinstance(skill.get("aliases", []), list):
                raise ValueError(
                    f"Aliases for '{skill.get('name')}' must be a list."
                )

    return dictionary


def _find_candidates(text: str, dictionary: dict) -> list[dict]:
    """Find all canonical names and aliases, retaining their text spans."""
    candidates = []

    for category, skills in dictionary.items():
        for skill in skills:
            skill_name = skill["name"]
            terms = [skill_name, *skill.get("aliases", [])]
            seen_terms = set()

            for term in terms:
                if not isinstance(term, str) or not term.strip():
                    continue

                term = term.strip()
                term_key = term.casefold()
                if term_key in seen_terms:
                    continue
                seen_terms.add(term_key)

                # Word boundaries on both sides prevent matches such as
                # Java inside JavaScript. re.escape handles C++, C#, .NET, etc.
                pattern = rf"(?<!\w){re.escape(term)}(?!\w)"
                is_canonical = term.casefold() == skill_name.casefold()

                for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                    candidates.append({
                        "start": match.start(),
                        "end": match.end(),
                        "length": match.end() - match.start(),
                        "name": skill_name,
                        "category": category,
                        "matched_as": term,
                        "is_canonical": is_canonical,
                    })

    return candidates


def extract_skills(
    text: str,
    dictionary_path: str | Path = DICTIONARY_PATH,
) -> list[dict]:
    """
    Extract recognized skills from CV text.

    Returns one record per distinct skill:
    {"name": ..., "category": ..., "matched_as": ...}

    When a longer skill phrase contains a shorter skill name (for example,
    AngularJS vs Angular, or C++ vs C), the longer phrase takes precedence
    for that occurrence. A separately mentioned shorter skill is still kept.
    """
    if not isinstance(text, str):
        raise TypeError("CV text must be a string.")
    if not text.strip():
        return []

    normalized_text = re.sub(r"\s+", " ", text)
    dictionary = load_skill_dictionary(dictionary_path)
    candidates = _find_candidates(normalized_text, dictionary)
    candidates.sort(
        key=lambda candidate: (
            -candidate["length"],
            not candidate["is_canonical"],
            candidate["name"].casefold(),
            candidate["start"],
        )
    )

    selected_spans = []
    selected_skills = {}

    for candidate in candidates:
        start, end = candidate["start"], candidate["end"]

        overlaps = any(
            start < selected_end and end > selected_start
            for selected_start, selected_end in selected_spans
        )
        if overlaps:
            continue

        selected_spans.append((start, end))
        selected_skills.setdefault(candidate["name"], {
            "name": candidate["name"],
            "category": candidate["category"],
            "matched_as": candidate["matched_as"],
        })

    return sorted(
        selected_skills.values(),
        key=lambda skill: skill["name"].casefold(),
    )
