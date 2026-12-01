import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ai_engine.section_extractor import extract_experience_projects
from education_certification_extractor import extract_education_certifications
from pdf_extractor import extract_text


def main() -> None:
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else TESTS_DIR / "test1.pdf"
    pdf_text = extract_text(pdf_path)
    sections = extract_experience_projects(pdf_text)
    sections.update(extract_education_certifications(pdf_text))

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print(f"CV section extraction: {pdf_path.name}")
    for name in ("experience", "projects", "education", "certifications"):
        content = sections[name]
        print(f"\n=== {name.title()} ===")
        print(content if content else "(section not found)")


if __name__ == "__main__":
    main()
