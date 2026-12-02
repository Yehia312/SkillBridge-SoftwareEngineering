import json
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from docx_extractor import extract_docx_text
from pdf_extractor import extract_text as extract_pdf_text
from skill_extractor import extract_skills

DOCX_SAMPLE = PROJECT_ROOT /"tests"/ "avinash G.docx"
PDF_SAMPLE = PROJECT_ROOT /"tests"/ "chenna kesava.pdf"


class TestCVExtractionPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docx_text = extract_docx_text(DOCX_SAMPLE)
        cls.pdf_text = extract_pdf_text(PDF_SAMPLE)
        cls.docx_skills = extract_skills(cls.docx_text)
        cls.pdf_skills = extract_skills(cls.pdf_text)

    def test_docx_extraction_content(self):
        self.assertIsInstance(self.docx_text, str)
        self.assertGreater(len(self.docx_text), 1000)
        self.assertIn("Avinash G", self.docx_text)
        self.assertIn("Core Java, SQL, PL/SQL", self.docx_text)
        self.assertIn("Jawaharlal Nehru Technological University", self.docx_text)

    def test_pdf_extraction_content(self):
        self.assertIsInstance(self.pdf_text, str)
        self.assertGreater(len(self.pdf_text), 1000)
        self.assertIn("CHENNA KESAVA", self.pdf_text)
        self.assertIn("469-677-7837", self.pdf_text)
        self.assertIn("Staples, Framingham, MA", self.pdf_text)

    def test_avinash_docx_skills(self):
        skill_names = {skill["name"] for skill in self.docx_skills}
        expected_skills = {
            "Java",
            "JavaScript",
            "HTML",
            "CSS",
            "React",
            "AngularJS",
            "Node.js",
            "Express.js",
            "Spring Boot",
            "REST API",
            "SQL",
            "MySQL",
            "PostgreSQL",
            "MongoDB",
            "PL/SQL",
            "Redis",
            "Git",
            "Docker",
            "Linux",
            "AWS",
        }
        missing = expected_skills - skill_names
        self.assertFalse(missing, f"Missing expected skills from Avinash CV: {missing}")
        self.assertNotIn("Angular", skill_names)

        additional_expected = {
            "Ember.js", "RequireJS", "JAXP", "JAXB", "JAX-RPC",
            "JNDI", "RMI", "Jersey", "Apache Axis",
            "IBM MQ", "Log4j", "Bower", "Grunt", "Gulp"
        }
        self.assertTrue(
            additional_expected.issubset(skill_names),
            f"Missing newly added Avinash CV skills: {additional_expected - skill_names}"
        )

        names_list = [s["name"] for s in self.docx_skills]
        self.assertEqual(names_list, sorted(names_list, key=str.casefold))
        for item in self.docx_skills:
            self.assertSetEqual(set(item.keys()), {"name", "category", "matched_as"})

    def test_chenna_pdf_skills(self):
        skill_names = {skill["name"] for skill in self.pdf_skills}
        expected_skills = {
            "Java",
            "Python",
            "C",
            "C++",
            "PHP",
            "JavaScript",
            "HTML",
            "CSS",
            "React",
            "AngularJS",
            "Node.js",
            "Spring Boot",
            "REST API",
            "SQL",
            "MySQL",
            "MongoDB",
            "PL/SQL",
            "Tableau",
            "Git",
            "GitHub",
            "Docker",
            "Linux",
            "AWS",
        }
        missing = expected_skills - skill_names
        self.assertFalse(missing, f"Missing expected skills from Chenna CV: {missing}")
        self.assertIn("AngularJS", skill_names)
        self.assertNotIn("Angular", skill_names)

        additional_expected = {
            "Adobe Flex", "Google Web Toolkit", "Dojo Toolkit", "Akka",
            "JAX-RPC", "JAXB", "Jersey", "IBM MQ", "Apache Axis",
            "Apache POI", "XStream", "Splunk", "Magento"
        }
        self.assertTrue(
            additional_expected.issubset(skill_names),
            f"Missing newly added Chenna CV skills: {additional_expected - skill_names}"
        )

    def test_angular_and_angularjs_are_distinct(self):
        skills = extract_skills("AngularJS is different from Angular.")
        skill_names = {skill["name"] for skill in skills}
        self.assertIn("AngularJS", skill_names)
        self.assertIn("Angular", skill_names)

    def test_longest_skill_match_prevents_partial_matches(self):
        skills = extract_skills("AngularJS, C++, and JavaScript.")
        skill_names = {skill["name"] for skill in skills}
        self.assertIn("AngularJS", skill_names)
        self.assertIn("C++", skill_names)
        self.assertIn("JavaScript", skill_names)
        self.assertNotIn("Angular", skill_names)
        self.assertNotIn("C", skill_names)
        self.assertNotIn("Java", skill_names)

    def test_invalid_inputs_and_edge_cases(self):
        with self.assertRaises(FileNotFoundError):
            extract_docx_text(TESTS_DIR / "non_existent.docx")
        with self.assertRaises(FileNotFoundError):
            extract_pdf_text(TESTS_DIR / "non_existent.pdf")

        with self.assertRaises(ValueError):
            extract_docx_text(PDF_SAMPLE)
        with self.assertRaises(ValueError):
            extract_pdf_text(DOCX_SAMPLE)

        self.assertEqual(extract_skills(""), [])
        self.assertEqual(extract_skills("   \n\t  "), [])


if __name__ == "__main__":
    if DOCX_SAMPLE.exists() and PDF_SAMPLE.exists():
        print("=== Avinash G (DOCX) Extracted Skills ===")
        print(json.dumps(extract_skills(extract_docx_text(DOCX_SAMPLE)), indent=2))
        print("\n=== Chenna Kesava (PDF) Extracted Skills ===")
        print(json.dumps(extract_skills(extract_pdf_text(PDF_SAMPLE)), indent=2))
        print("\nRunning unit tests...\n")

    unittest.main()