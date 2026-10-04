"""Check the new scoped manuscript section against public verified artifacts."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def check(text,report,validation,verification):
    section=' '.join(text.split('### 5.14 ',1)[1].split('## 6.',1)[0].split())
    cell=next(r for r in report['all_54_cells'] if (r['config'],r['pool'],r['human_fraction'])==('hot/1','all',.1))
    a,b,d=(cell['endpoints'][m] for m in ('combined_atomic','combined_extra','base_disagreement'))
    contrast=cell['contrasts']['combined_atomic minus combined_extra']['metrics']['error_recall']
    baseline=cell['contrasts']['combined_atomic minus base_disagreement']['metrics']['error_recall']
    allocation=next(r for r in report['allocations'] if r['config']=='hot/1')
    summaries={r['phase']:r for r in validation['summaries']}
    unavailable=summaries['atomic']['unavailable_images']
    calls=[summaries[p]['visual_calls'] for p in ('atomic','extra_judge')]
    low=sum(summaries[p]['low_binary_mass_below_09'] for p in ('atomic','extra_judge'))
    fmt=lambda x:f'{100*x:.2f}'
    snippets=[f'{calls[0]} atomic and {calls[1]} extra holistic calls',f'all{unavailable} atomic-unavailable images',
        f'and{low} low-binary-mass calls',f'common cap is{allocation["cap_seconds"]:.2f} seconds',
        f'finds{a["captured_error_events"]} of{a["error_events"]} errors ({fmt(a["error_recall"])}%)',
        f'versus{b["captured_error_events"]} ({fmt(b["error_recall"])}%)',
        f'+{fmt(contrast["difference_a_minus_b"])} percentage points (95% CI [{fmt(contrast["ci95_low"])},{fmt(contrast["ci95_high"])}])',
        f'finds{d["captured_error_events"]} errors ({fmt(d["error_recall"])}%)',
        f'+{fmt(baseline["difference_a_minus_b"])} percentage points (95% CI [{fmt(baseline["ci95_low"])},{fmt(baseline["ci95_high"])}])',
        f'supplies{len(allocation["channels"]["atomic"]["acquired_ids"])} usable images versus{len(allocation["channels"]["extra_judge"]["acquired_ids"])}',
        f';{len(allocation["fallback_ids"]["atomic"])} atomic-fallback images',
        f'All{len(report["all_54_cells"])} cost/pool/human-budget cells',
        f'passes{verification["numeric_identity_checks"]} checks']
    strata=cell['strata']['atomic']
    snippets.append(f'selected{strata["acquired_usable"]["selected"]} usable images contain{strata["acquired_usable"]["captured_error_events"]} errors and{strata["fallback"]["selected"]} fallback images contain{strata["fallback"]["captured_error_events"]}')
    for snippet in snippets:
        if snippet not in section:raise ValueError('matched-resource manuscript mismatch: '+snippet)
    return len(snippets)


def main():
    root=ROOT/'research/artifacts'
    load=lambda name:json.loads((root/name).read_text())
    count=check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
        load('matched_resource_performance_2026-10-04.json'),load('matched_acquisition_full_check_2026-10-04.json'),
        load('matched_resource_independent_check_2026-10-04.json'))
    print(json.dumps(dict(passed=True,checked_snippets=count,scope='section5.14 selected numerical prose; not all manuscript claims')))


if __name__=='__main__':main()
