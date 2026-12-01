import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from education_certification_extractor import extract_education_certifications
from ai_engine.section_extractor import extract_experience_projects

def extract_sections(text):
    sections = extract_experience_projects(text)
    sections.update(extract_education_certifications(text))
    return sections


class TestCVSectionExtractor(unittest.TestCase):
    def test_extracts_all_supported_sections(self):
        cv_text = """
        PROFESSIONAL EXPERIENCE
        Software Engineer at Example Corp
        Built and maintained web services.

        Projects:
        Job matching platform
        Created a CV analysis tool.

        Certifications
        AWS Certified Developer

        Education
        BSc in Computer Science
        Example University
        """

        sections = extract_sections(cv_text)

        self.assertEqual(set(sections), {
            "experience", "projects", "certifications", "education"
        })
        self.assertIn("Software Engineer at Example Corp", sections["experience"])
        self.assertIn("Job matching platform", sections["projects"])
        self.assertIn("AWS Certified Developer", sections["certifications"])
        self.assertIn("Example University", sections["education"])

    def test_supports_heading_variants_and_formatting(self):
        cv_text = """
        1. Work History:
        Backend Developer
        # Academic Projects
        Course registration app
        Licenses & Certifications:
        First Aid Certificate
        Academic Background
        BSc, Example University
        """

        sections = extract_sections(cv_text)

        self.assertIn("Backend Developer", sections["experience"])
        self.assertIn("Course registration app", sections["projects"])
        self.assertIn("First Aid Certificate", sections["certifications"])
        self.assertIn("BSc, Example University", sections["education"])

    def test_missing_sections_are_empty_strings(self):
        sections = extract_sections("Education\nBSc in Computer Science")

        self.assertEqual(sections["education"], "BSc in Computer Science")
        self.assertEqual(sections["experience"], "")
        self.assertEqual(sections["projects"], "")
        self.assertEqual(sections["certifications"], "")

    def test_repeated_sections_are_combined(self):
        cv_text = """
        Experience
        First role
        Projects
        First project
        Work Experience
        Second role
        """

        sections = extract_sections(cv_text)

        self.assertIn("First role", sections["experience"])
        self.assertIn("Second role", sections["experience"])
        self.assertIn("\n\n", sections["experience"])
        self.assertEqual(sections["projects"], "First project")

    def test_ignores_text_before_first_recognized_section(self):
        sections = extract_sections(
            "Candidate Name\nContact details\nEducation\nBSc"
        )

        self.assertNotIn("Candidate Name", sections["education"])
        self.assertEqual(sections["education"], "BSc")

    def test_prose_mentions_do_not_start_a_section(self):
        sections = extract_sections(
            "Experience\nWorked as a project manager.\nBuilt a product."
        )

        self.assertIn("Worked as a project manager.", sections["experience"])
        self.assertIn("Built a product.", sections["experience"])
        self.assertEqual(sections["projects"], "")

    def test_recognizes_educational_details_and_deduplicates_sections(self):
        text = """Educational Details:
Bachelors in Computer Science
Professional Experience:
Same role and responsibilities
Professional Experience:
Same role and responsibilities"""

        sections = extract_sections(text)

        self.assertIn("Bachelors in Computer Science", sections["education"])
        self.assertEqual(
            sections["experience"], "Same role and responsibilities"
        )
    def test_sections_stop_when_another_section_type_starts(self):
        text = """Educational Details:
Bachelors in Computer Science
Certifications:
Oracle Certified Associate
Professional Experience:
First Citizens Bank role details"""

        sections = extract_sections(text)

        self.assertIn("Bachelors in Computer Science", sections["education"])
        self.assertIn("Oracle Certified Associate", sections["certifications"])
        self.assertNotIn("First Citizens Bank", sections["certifications"])
        self.assertIn("First Citizens Bank", sections["experience"])
    def test_empty_text_returns_empty_sections(self):
        sections = extract_sections("")

        self.assertEqual(
            sections,
            {
                "experience": "",
                "projects": "",
                "certifications": "",
                "education": "",
            },
        )

    def test_non_string_input_raises_type_error(self):
        with self.assertRaises(TypeError):
            extract_sections(None)


if __name__ == "__main__":
    unittest.main()


