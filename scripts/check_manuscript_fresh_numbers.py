"""Named fresh-panel prose/aggregate associations, not a full paper certificate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, aggregate, sensitivity):
    section = ' '.join(text.split('### 5.18 ', 1)[1].split('## 6.', 1)[0].split())
    answers = aggregate['answers']
    flux, ming = [aggregate['human_by_generator'][k] for k in ('flux2', 'ming')]
    qwen, gemma = [aggregate['judges'][k]['overall'] for k in
                  ('Qwen/Qwen3.8-27B', 'google/gemma-4-26B-A4B-it')]
    pair = aggregate['paired']
    cell = pair['results']['all']
    expected = [
        f"The reviewer completed all {sum(answers.values())} judgments: {answers['yes']} Yes, {answers['no']} No and five Uncertain.",
        f"{100*flux['image_equal_weight_lower']:.2f}--{100*flux['image_equal_weight_upper']:.2f}% for FLUX.2 and {100*ming['image_equal_weight_lower']:.2f}--{100*ming['image_equal_weight_upper']:.2f}% for Ming.",
        f"{qwen['certain_compared']} certain human judgments and Gemma4 from seven.",
        f"Qwen minus Gemma mismatch was {100*cell['difference_qwen_minus_gemma']:.2f} percentage points ({pair['replicates']:,} resamples, seed {pair['seed']}; 95% interval [{100*cell['ci95_low']:.2f}, {100*cell['ci95_high']:.2f}]).",
        f"all {sensitivity['scenarios']} hypothetical binary completions",
        f"{100*sensitivity['qwen_range'][0]:.2f}--{100*sensitivity['qwen_range'][1]:.2f}% for Qwen and {100*sensitivity['gemma_range'][0]:.2f}--{100*sensitivity['gemma_range'][1]:.2f}% for Gemma.",
    ]
    # Word-valued counts need explicit provenance checks, not digit presence.
    if (answers['uncertain'], qwen['mismatches'], gemma['mismatches'], cell['prompts_with_difference']) != (5, 5, 7, 2):
        raise ValueError('word-valued count no longer matches evidence')
    expected.extend(('Qwen3.8 differed from five of', 'Only two prompts had nonzero differences'))
    if sensitivity['unknown_predictions_both_yes'] != answers['uncertain']:
        raise ValueError('uncertain prediction claim no longer holds')
    if not all(abs(x-cell['difference_qwen_minus_gemma']) < 1e-12 for x in sensitivity['difference_range']):
        raise ValueError('constant difference sensitivity claim no longer holds')
    if any(not (claim in section) for claim in expected):
        raise ValueError('fresh panel named prose/aggregate association mismatch')
    return len(expected)


def main():
    load = lambda p: json.loads((ROOT/'research/artifacts'/p).read_text(encoding='utf-8'))
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
                  load('fresh_human_panel_aggregate_v2_2026-10-05.json'),
                  load('fresh_uncertain_sensitivity_2026-10-05.json'))
    print(f'OK: {count} named fresh prose associations; not all claims or raw-label replay')


if __name__ == '__main__':
    main()
