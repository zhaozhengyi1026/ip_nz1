import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_fresh_prompt_pairs import analyze


class PairedTest(unittest.TestCase):
    def summary(self):
        prompts={str(i):{c:dict(images_with_certain_comparisons=2,image_equal_weight_certain_mismatch_fraction=i/20)
                         for c in ('flux2','ming')} for i in range(12)}
        return dict(complete_export=True,prompts=prompts,judges={name:dict(prompts=prompts)
            for name in ('Qwen/Qwen3.8-27B','google/gemma-4-26B-A4B-it')})

    def test_identical_zero_difference(self):
        result=analyze(self.summary())
        for cell in result['results'].values():
            self.assertEqual((cell['difference_qwen_minus_gemma'],cell['ci95_low'],cell['ci95_high']),(0,0,0))

    def test_missing_comparison_rejected(self):
        summary=self.summary()
        summary['judges']['Qwen/Qwen3.8-27B']['prompts']['0']['flux2']['images_with_certain_comparisons']=1
        with self.assertRaises(ValueError):analyze(summary)


if __name__=='__main__':unittest.main()
