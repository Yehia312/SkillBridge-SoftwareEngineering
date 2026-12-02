from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from docx_extractor import extract_docx_text
from education_certification_extractor import extract_education_certifications
from evidence_classifier import classify_skills
from pdf_extractor import extract_text as extract_pdf_text
from section_extractor import extract_experience_projects
from skill_extractor import extract_skills

_BULLET = re.compile(r"(?m)^\s*[•●▪◦\uf0b7\ufffd]\s*")
_EXPERIENCE_DATE = re.compile(
    r"\b(?:19|20)\d{2}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{4}\b",
    re.IGNORECASE,
)


def _paragraphs(text: str) -> list[str]:
    return [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]


def _bullet_blocks(text: str) -> list[str]:
    """Split bullet entries, retaining wrapped continuation lines per entry."""
    markers = list(_BULLET.finditer(text))
    if not markers:
        return []

    blocks = []
    for index, marker in enumerate(markers):
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        block = text[marker.end():end].strip()
        if block:
            blocks.append(block)
    return blocks


def _experience_blocks(text: str) -> list[str]:
    paragraphs = _paragraphs(text)
    if not paragraphs:
        return []

    entries: list[str] = []
    current: list[str] = []
    for paragraph in paragraphs:
        first_line = paragraph.splitlines()[0].strip()
        starts_job = (
            bool(re.match(r"^(?:client|employer|company)\s*:", first_line, re.I))
            or (
                len(first_line) <= 220
                and bool(_EXPERIENCE_DATE.search(first_line))
                and not re.match(
                    r"^(?:responsibilities|environment|description)\b",
                    first_line,
                    re.I,
                )
            )
        )
        if starts_job and current:
            entries.append("\n\n".join(current).strip())
            current = []
        current.append(paragraph)

    if current:
        entries.append("\n\n".join(current).strip())
    return entries


def _project_blocks(text: str) -> list[str]:
    labelled = re.split(
        r"(?im)(?=^\s*(?:project\s*(?:name)?\s*:)\s*)", text
    )
    labelled = [block.strip() for block in labelled if block.strip()]
    if len(labelled) > 1 or (
        labelled and re.match(r"(?i)^project\s*(?:name)?\s*:", labelled[0])
    ):
        return labelled

    return _bullet_blocks(text) or _paragraphs(text)


def _section_blocks(section: str, text: str) -> list[str]:
    if not text.strip():
        return []
    if section == "experience":
        return _experience_blocks(text)
    if section == "projects":
        return _project_blocks(text)
    return _bullet_blocks(text) or _paragraphs(text)


def analyze_cv(file_path: str | Path) -> dict[str, Any]:
    """Extract a CV into JSON-ready skills and individual section blocks."""
    path = Path(file_path)
    suffix = path.suffix.casefold()
    if suffix == ".pdf":
        full_text = extract_pdf_text(path)
    elif suffix == ".docx":
        full_text = extract_docx_text(path)
    else:
        raise ValueError("Only PDF and DOCX CV files are supported.")

    skills = extract_skills(full_text)
    sections = extract_experience_projects(full_text)
    sections.update(extract_education_certifications(full_text))
    classified = classify_skills(skills, sections)
    demonstrated_names = {item["name"] for item in classified["verified"]}

    return {
        "skills": [
            {
                "name": skill["name"],
                "status": (
                    "demonstrated"
                    if skill["name"] in demonstrated_names
                    else "listed"
                ),
            }
            for skill in skills
        ],
        "projects": _section_blocks("projects", sections["projects"]),
        "experience": _section_blocks("experience", sections["experience"]),
        "education": _section_blocks("education", sections["education"]),
        "certifications": _section_blocks(
            "certifications", sections["certifications"]
        ),
    }


def save_analysis_json(
    analysis: dict[str, Any], output_path: str | Path
) -> Path:
    """Write analysis as UTF-8 JSON and return the output path."""
    path = Path(output_path)
    path.write_text(
        json.dumps(analysis, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cv_path", help="Path to a PDF or DOCX CV")
    parser.add_argument(
        "-o", "--output", help="Optional JSON output path; prints JSON if omitted"
    )
    arguments = parser.parse_args()

    analysis = analyze_cv(arguments.cv_path)
    if arguments.output:
        output_path = save_analysis_json(analysis, arguments.output)
        print(f"Wrote CV analysis to {output_path}")
    else:
        print(json.dumps(analysis, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
