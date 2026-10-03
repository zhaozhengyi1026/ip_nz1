"""Check selected agreement, oracle and descriptive-slice prose aggregates."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, structure, generators, oracle, selections, slices, provenance):
    checked = 0

    def require(section, snippets):
        nonlocal checked
        prose = ' '.join(text.split('### '+section+' ', 1)[1].split('### ', 1)[0].split())
        for snippet in snippets:
            if snippet not in prose:
                raise ValueError(f'section{section} mismatch: {snippet}')
        checked += len(snippets)

    pool = structure['pools']['all']
    primary = pool['configurations']['error_0.25__agreement_0.1']
    overall = next(r for r in slices if r['pool']=='all' and r['dimension']=='overall')
    snippets = [f"contains {primary['error_events']} significant errors",
                f"absolute error mass {float(overall['mean_absolute_error'])*int(overall['images']):.3f}",
                f"Pearson {pool['pearson_disagreement_vs_absolute_error']:.3f}; Spearman {pool['spearman_disagreement_vs_absolute_error']:.3f}",
                f"{100*primary['agreement_region_fraction']:.1f}% of all images",
                f"{100*primary['fraction_of_all_error_events_in_agreement_region']:.1f}% of all significant errors",
                f"{primary['common_error_events']} errors, or {100*primary['common_error_fraction_of_all_errors']:.1f}%",
                f"captures only {100*primary['common_error_recall_of_disagreement_selection']:.2f}%"]
    all_generators = [r for r in generators if r['pool']=='all']
    rates = [float(r['fraction_of_all_error_events_in_agreement_region']) for r in all_generators]
    seen = [int(r['pool_size']) for r in generators if r['pool']=='seen_generators']
    held = structure['pools']['heldout_generator']['configurations']['error_0.25__agreement_0.1']
    snippets.extend([f"Across the {len(all_generators)} observed generator slices",
                     f"{100*min(rates):.1f}% to {100*max(rates):.1f}%",
                     f"Dreamina slice is {100*held['fraction_of_all_error_events_in_agreement_region']:.1f}%",
                     f"{min(seen)}–{max(seen)} images each"])
    configs = [pool['configurations'][f'error_0.25__agreement_{v}'] for v in (0.05, 0.1, 0.2)]
    snippets.extend([', '.join(f"{100*c['fraction_of_all_error_events_in_agreement_region']:.1f}%" for c in configs[:2])+f", and {100*configs[2]['fraction_of_all_error_events_in_agreement_region']:.1f}%",
                     ', '.join(f"{100*c['common_error_recall_of_disagreement_selection']:.2f}%" for c in configs[:2])+f", and {100*configs[2]['common_error_recall_of_disagreement_selection']:.2f}%"])
    require('5.1', snippets)
    o = oracle['pools']['all']['budgets']['b10']
    recall = o['threshold_metrics']['error_0.25']['error_recall']
    mass = o['captured_error_mass_fraction']
    d = next(r for r in selections if r['pool']=='all' and r['budget_name']=='b10' and r['method']=='discrepancy')
    require('5.5', [f'Recall {recall:.4f} and mass {mass:.4f}',
                    f"{100*float(d['error_recall'])/recall:.1f}% and {100*float(d['captured_error_mass_fraction'])/mass:.1f}%"])
    def bins(dimension, labels):
        return [next(r for r in slices if r['pool']=='all' and r['dimension']==dimension and r['slice']==label) for label in labels]
    q = bins('question_count_bin', ['0', '1-3', '4-6', '7+'])
    h = bins('human_spread_bin', ['0', '(0,0.125]', '(0.125,0.25]', '>0.25'])
    require('5.9', [f"All {provenance['images_verified']} image-path/prompt/reference joins and {provenance['aggregate_rows']} aggregate slices",
                    'contain '+'/'.join(r['images'] for r in q)+' images',
                    '/'.join(f"{100*float(r['error_rate']):.2f}" for r in q)+'%',
                    'counts are '+'/'.join(r['images'] for r in h),
                    '/'.join(f"{100*float(r['error_rate']):.2f}" for r in h)+'%',
                    f"{h[0]['error_events']} of {h[0]['images']} images"])
    return checked


def load_inputs():
    a = ROOT/'research/artifacts'
    def js(name):
        return json.loads((a/name).read_text(encoding='utf-8'))
    def rows(name):
        with (a/name).open(encoding='utf-8', newline='') as handle:
            return list(csv.DictReader(handle))
    return [js('evalmuse_test_2600_error_structure.json'),
            rows('evalmuse_test_2600_generator_error_structure.csv'),
            js('evalmuse_test_2600_exploratory_oracle_ceiling.json'),
            rows('evalmuse_test_2600_selection_results.csv'),
            rows('exploratory_error_slices.csv'), js('exploratory_error_slices_provenance.json')]


def main():
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'), *load_inputs())
    print(json.dumps(dict(valid=True, checked_snippets=count,
                         scope='selected sections5.1,5.5,5.9 saved-aggregate prose',
                         all_manuscript_numbers_verified=False, raw_data_recomputed=False)))


if __name__ == '__main__':
    main()
