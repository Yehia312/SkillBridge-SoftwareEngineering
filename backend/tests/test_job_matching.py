import sys, unittest
sys.path.insert(0, ".")
from backend.services.job_matching import calculate_match, rank_jobs
from backend.services.recommendation_engine import recommend_jobs

class TestJobMatching(unittest.TestCase):
    def test_all(self):
        self.assertEqual(calculate_match(["python", "SQL"], ["Python", "SQL"])["matching_score"], 100.0)
        jobs = [
            {"id": 1, "title": "Backend Developer", "required_skills": ["Python", "SQL", "Docker"]},
            {"id": 2, "title": "Data Analyst Intern", "required_skills": ["Python", "SQL", "Git"]},
            {"id": 3, "title": "Designer", "required_skills": ["Figma"]},
        ]
        self.assertEqual(rank_jobs(["Python", "SQL", "Git"], jobs=jobs)[0]["title"], "Data Analyst Intern")
        self.assertEqual(len(recommend_jobs(["Python", "SQL", "Git"], min_score=50.0, top_n=2, jobs=jobs)), 2)

if __name__ == "__main__":
    unittest.main()
