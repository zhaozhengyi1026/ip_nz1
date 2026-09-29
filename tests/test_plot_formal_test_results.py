import shutil
import unittest
from pathlib import Path

from scripts.plot_formal_test_results import budget_figure, generator_figure, read_rows, sha256


class PlotFormalTestResultsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_plot_formal_test_results"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_figures_are_nonempty_and_deterministic(self):
        artifacts = self.root / "research" / "artifacts"
        budget = self.temp / "budget.png"; generators = self.temp / "generators.png"
        selection_rows = read_rows(artifacts / "evalmuse_test_2600_selection_results.csv")
        generator_rows = read_rows(artifacts / "evalmuse_test_2600_generator_error_structure.csv")
        budget_figure(selection_rows, budget); generator_figure(generator_rows, generators)
        first = sha256(budget), sha256(generators)
        budget_figure(selection_rows, budget); generator_figure(generator_rows, generators)
        self.assertEqual(first, (sha256(budget), sha256(generators)))
        self.assertGreater(budget.stat().st_size, 100_000)
        self.assertGreater(generators.stat().st_size, 100_000)


if __name__ == "__main__":
    unittest.main()
