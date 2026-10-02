"""Rebuild four published PNGs in fresh workspace Temp and compare actual bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if not output.is_relative_to((ROOT / 'Temp').resolve()) or output.exists():
        raise ValueError('use a fresh directory beneath workspace Temp')
    output.mkdir(parents=True)
    scripts, artifacts = ROOT / 'scripts', ROOT / 'research/artifacts'
    commands = [
        [sys.executable, str(scripts / 'plot_formal_test_results.py'), '--output-dir', str(output), '--receipt', str(output / 'formal-receipt.json')],
        [sys.executable, str(scripts / 'plot_failure_review_summary.py'), '--summary', str(artifacts / 'evalmuse_test_2600_failure_review_summary.json'), '--output', str(output / 'failure_review_by_stratum.png')],
        [sys.executable, str(scripts / 'plot_resource_template_cost.py'), '--output-dir', str(output)],
    ]
    for command in commands:
        subprocess.run(command, check=True)
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    results = {}
    for name in ('formal_budget_curves.png', 'agreement_errors_by_generator.png', 'failure_review_by_stratum.png', 'exploratory_resource_cost_effect.png'):
        rebuilt, published = sha(output / name), sha(ROOT / 'research/figures' / name)
        results[name] = dict(rebuilt_sha256=rebuilt, published_sha256=published, byte_identical=rebuilt==published)
    receipt = dict(figures=results, all_four_pngs_byte_identical=all(r['byte_identical'] for r in results.values()),
        resource_svg_sha256=sha(output / 'exploratory_resource_cost_effect.svg'),
        svg_note='Current script fixes SVG IDs; historical published SVG IDs may differ.',
        raw_inference_reproduced=False, source='committed public aggregate inputs')
    with (output / 'rebuild-audit.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))
    if not receipt['all_four_pngs_byte_identical']:
        raise ValueError('published PNG mismatch; inspect before replacing any figure')


if __name__ == '__main__':
    main()
