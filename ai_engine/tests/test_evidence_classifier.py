import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = TESTS_DIR.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from evidence_classifier import classify_skills


class TestEvidenceClassifier(unittest.TestCase):
    def test_splits_skills_by_experience_and_project_evidence(self):
        skills = [
            {"name": "Java", "category": "programming_languages"},
            {"name": "Python", "category": "programming_languages"},
            {"name": "Git", "category": "tools"},
        ]
        sections = {
            "experience": "Built a Java service for account processing.",
            "projects": "Created a Python data analysis project.",
        }

        result = classify_skills(skills, sections)

        self.assertEqual(
            [skill["name"] for skill in result["verified"]],
            ["Java", "Python"],
        )
        self.assertEqual(
            [skill["name"] for skill in result["needs_verification"]],
            ["Git"],
        )
        self.assertEqual(result["verified"][0]["evidence_sections"], ["experience"])
        self.assertEqual(result["verified"][1]["evidence_sections"], ["projects"])
        self.assertEqual(result["needs_verification"][0]["evidence_sections"], [])

    def test_matches_dictionary_aliases(self):
        result = classify_skills(
            ["JavaScript"],
            {"experience": "Implemented the interface using JS."},
        )

        self.assertEqual(len(result["verified"]), 1)
        self.assertEqual(result["verified"][0]["evidence_sections"], ["experience"])
        self.assertEqual(result["needs_verification"], [])

    def test_education_and_certifications_do_not_verify_a_skill(self):
        result = classify_skills(
            ["Java"],
            {
                "education": "Studied Java at university.",
                "certifications": "Java certificate.",
            },
        )

        self.assertEqual(result["verified"], [])
        self.assertEqual(result["needs_verification"][0]["name"], "Java")

    def test_accepts_unlisted_custom_skill_names(self):
        result = classify_skills(
            ["Custom Platform"],
            {"projects": "Built an integration for Custom Platform."},
        )

        self.assertEqual(result["verified"][0]["name"], "Custom Platform")

    def test_missing_sections_are_treated_as_empty(self):
        result = classify_skills(["Python"], {})

        self.assertEqual(result["verified"], [])
        self.assertEqual(result["needs_verification"][0]["name"], "Python")

    def test_environment_lists_do_not_count_as_demonstration(self):
        result = classify_skills(
            ["Python"],
            {
                "experience": (
                    "Environment: Java, Python, SQL\n"
                    "More listed tools"
                )
            },
        )

        self.assertEqual(result["verified"], [])
        self.assertEqual(result["needs_verification"][0]["name"], "Python")

    def test_single_letter_skill_does_not_match_unrelated_text(self):
        result = classify_skills(
            ["R"],
            {"experience": "Designed Java bean components and O/R mapping."},
        )

        self.assertEqual(result["verified"], [])
        self.assertEqual(result["needs_verification"][0]["name"], "R")

    def test_single_letter_skill_matches_contextual_use(self):
        result = classify_skills(
            ["R"],
            {"projects": "Wrote the data analysis script using R."},
        )

        self.assertEqual(result["verified"][0]["evidence_sections"], ["projects"])
    def test_rejects_invalid_inputs(self):
        with self.assertRaises(TypeError):
            classify_skills("Java", {})
        with self.assertRaises(TypeError):
            classify_skills(["Java"], {"projects": None})
        with self.assertRaises(ValueError):
            classify_skills([{}], {})
        with self.assertRaises(TypeError):
            classify_skills([123], {})


if __name__ == "__main__":
    unittest.main()

