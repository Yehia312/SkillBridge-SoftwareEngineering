import json
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cv_analyzer import analyze_cv, save_analysis_json


class TestCVAnalyzer(unittest.TestCase):
    def test_pdf_returns_frontend_ready_json_structure(self):
        analysis = analyze_cv(TESTS_DIR / "test1.pdf")

        self.assertEqual(
            set(analysis),
            {"skills", "projects", "experience", "education", "certifications"},
        )
        self.assertTrue(all(
            set(skill) == {"name", "status"}
            and skill["status"] in {"demonstrated", "listed"}
            for skill in analysis["skills"]
        ))
        status_by_name = {skill["name"]: skill["status"] for skill in analysis["skills"]}
        self.assertEqual(status_by_name["Java"], "demonstrated")
        self.assertEqual(status_by_name["R"], "listed")
        self.assertEqual(status_by_name["Python"], "listed")
        self.assertTrue(analysis["experience"])
        self.assertTrue(analysis["education"])
        self.assertTrue(analysis["certifications"])
        json.dumps(analysis)

    def test_cv_sections_are_split_into_individual_blocks(self):
        from cv_analyzer import _section_blocks

        experience = """Company A, New York January 2022 to Present
Role: Developer
Built an API.

Company B, Boston March 2020 to December 2021
Role: Engineer
Maintained a database."""
        projects = """Project: Student Management System
Built a system for student records.
Project Name: Job Matching App
Matched candidates to jobs."""
        education = """� BSc Computer Science, Example University
� MSc Data Science, Example Institute"""
        certifications = """� AWS Certified Developer
� Oracle Certified Associate"""

        self.assertEqual(len(_section_blocks("experience", experience)), 2)
        self.assertEqual(len(_section_blocks("projects", projects)), 2)
        self.assertEqual(len(_section_blocks("education", education)), 2)
        self.assertEqual(len(_section_blocks("certifications", certifications)), 2)
        self.assertIn("Student Management System", _section_blocks("projects", projects)[0])
        self.assertIn("Built an API", _section_blocks("experience", experience)[0])
    def test_demonstration_pdf_has_multiple_section_blocks(self):
        analysis = analyze_cv(TESTS_DIR / "test2.pdf")

        self.assertEqual(len(analysis["experience"]), 2)
        self.assertEqual(len(analysis["projects"]), 2)
        self.assertEqual(len(analysis["education"]), 2)
        self.assertEqual(len(analysis["certifications"]), 2)
        self.assertIn("Northstar Learning", analysis["experience"][0])
        self.assertIn("Student Management System", analysis["projects"][0])
    def test_docx_is_supported(self):
        analysis = analyze_cv(TESTS_DIR / "avinash G.docx")

        self.assertTrue(analysis["skills"])
        self.assertTrue(all(
            skill["status"] in {"demonstrated", "listed"}
            for skill in analysis["skills"]
        ))
        json.dumps(analysis)
    def test_saves_valid_json_file(self):
        import tempfile

        analysis = {"skills": [], "projects": [], "experience": []}
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "analysis.json"
            saved_path = save_analysis_json(analysis, output)
            self.assertEqual(json.loads(saved_path.read_text(encoding="utf-8")), analysis)
    def test_unsupported_file_type_raises_value_error(self):
        with self.assertRaises(ValueError):
            analyze_cv(TESTS_DIR / "test1.txt")


if __name__ == "__main__":
    unittest.main()




