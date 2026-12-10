"""Smoke/unit tests for the ISC pipeline stages.

Run:  python -m unittest discover -s tests -v
These tests pin the bugs fixed in troubleshoot.md (1.1 path split-brain,
1.2 FileHandler-before-makedirs crash, 4.2 Stage M NaN on empty subjects).
"""

import math
import os
import sys
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, REPO_ROOT)


class TestSharedPaths(unittest.TestCase):
    def test_all_stages_share_data_layout(self):
        import download_and_process as dl
        import stage_j_extractor as sj
        import stage_k_practice_generator as sk
        import stage_m_gap_analyzer as sm

        expected_output = os.path.join(REPO_ROOT, "data", "output")
        self.assertEqual(os.path.normpath(dl.OUTPUT_DIR), os.path.normpath(expected_output))
        self.assertEqual(os.path.normpath(sj.OUTPUT_DIR), os.path.normpath(expected_output))
        self.assertEqual(os.path.normpath(sk.INPUT_CSV), os.path.join(expected_output, "question_database.csv"))
        self.assertEqual(os.path.normpath(sm.INPUT_CSV), os.path.join(expected_output, "question_database.csv"))
        self.assertEqual(os.path.normpath(dl.DOWNLOAD_DIR), os.path.join(REPO_ROOT, "data", "downloads"))

    def test_log_dirs_created_before_filehandler(self):
        # Regression: stage_j/k/m crashed with FileNotFoundError on a fresh
        # clone because logging.FileHandler ran before makedirs(LOG_DIR).
        import stage_j_extractor as sj

        self.assertTrue(os.path.isdir(sj.LOG_DIR))


class TestStageJHelpers(unittest.TestCase):
    def test_parse_marks(self):
        from stage_j_extractor import parse_marks

        self.assertEqual(parse_marks("2"), 2)
        self.assertEqual(parse_marks("4x2"), 2)  # legacy semantics: last component
        self.assertEqual(parse_marks("1x5=5"), 5)
        self.assertEqual(parse_marks("nonsense"), 1)

    def test_infer_topic(self):
        from stage_j_extractor import infer_topic

        topic, confidence = infer_topic("Physics", "A capacitor in an electric field, potential and dipole.")
        self.assertEqual(topic, "Electrostatics")
        self.assertGreater(confidence, 0.0)


class TestStageMEmptySubject(unittest.TestCase):
    def test_no_nan_scores_when_subject_missing(self):
        import pandas as pd
        import stage_m_gap_analyzer as sm

        df = pd.DataFrame(
            {
                "subject": ["Physics"],
                "topic_mapping": ["Electrostatics"],
                "estimated_marks": [2],
            }
        )
        df = sm.map_topics_to_syllabus(df)
        records = sm.analyze_gaps(df)
        self.assertTrue(records)
        for rec in records:
            self.assertTrue(math.isfinite(rec.coverage_score), rec)
            self.assertIn(rec.gap_status, ("Strong", "Adequate", "Gap Identified"))


class TestDashboardData(unittest.TestCase):
    def test_committed_outputs_load(self):
        csv_path = os.path.join(REPO_ROOT, "data", "output", "question_database.csv")
        if not os.path.exists(csv_path):
            self.skipTest("committed question_database.csv not present")
        import generate_dashboard_final as gd

        dfs = gd.load_data()
        self.assertIsNotNone(dfs["questions"])
        self.assertGreater(len(dfs["questions"]), 0)
        html = gd.generate_html(dfs)
        self.assertIn("ISC Class XII Analytics Dashboard", html)


if __name__ == "__main__":
    unittest.main()
