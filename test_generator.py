"""
test_generator.py
Unit and integration tests for generate_data.py.
"""
import unittest
import pandas as pd
from generate_data import generate_dataset, DEFAULT_CREATOR_PROFILES

class TestSyntheticDataGenerator(unittest.TestCase):
    def test_default_generation(self):
        df = generate_dataset(num_creators=3, days=30, seed=42)
        expected_cols = ['date', 'creator', 'platform', 'username', 'followers', 'following', 'posts']
        for col in expected_cols:
            self.assertIn(col, df.columns)
        self.assertGreater(len(df), 0)
        self.assertTrue((df['followers'] > 0).all())
        self.assertTrue((df['posts'] >= 0).all())

    def test_custom_creators_and_platforms(self):
        custom_creators = ["Nova", "Orion"]
        custom_platforms = ["YouTube", "Twitter"]
        df = generate_dataset(
            creators=custom_creators,
            platforms=custom_platforms,
            days=15,
            seed=123
        )
        self.assertCountEqual(df['creator'].unique().tolist(), custom_creators)
        self.assertTrue(set(df['platform'].unique()).issubset(set(custom_platforms)))
        self.assertEqual(len(df['date'].unique()), 15)

    def test_reproducible_seed(self):
        df1 = generate_dataset(num_creators=2, days=10, seed=999)
        df2 = generate_dataset(num_creators=2, days=10, seed=999)
        pd.testing.assert_frame_equal(df1, df2)

if __name__ == "__main__":
    unittest.main()

