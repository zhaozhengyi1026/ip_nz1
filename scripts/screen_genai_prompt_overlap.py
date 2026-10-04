"""Label-free lexical candidate screening against the complete prior source."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prompts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    projected = json.loads(args.prompts.read_text(encoding='utf-8'))
    if projected['rating_values_decoded'] is not False:
        raise ValueError('label-blind projection required')
    source = Path('research/artifacts/evalmuse_full_manifest.csv')
    groups = {}
    with source.open(encoding='utf-8', newline='') as handle:
        for row in csv.DictReader(handle):
            identity, prompt = row['prompt_group'], row['prompt']
            if identity in groups and groups[identity] != prompt:
                raise ValueError('inconsistent source prompt')
            groups[identity] = prompt
    old = [dict(prompt_group=k, prompt=v) for k, v in sorted(groups.items())]
    new = projected['samples']
    canonical = lambda s: re.sub(r'\s+', '', s.casefold())
    matrix = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), lowercase=True).fit_transform(
        [r['prompt'] for r in old + new])
    similarities = cosine_similarity(matrix[:len(old)], matrix[len(old):])
    pairs = []
    for i, a in enumerate(old):
        for j, b in enumerate(new):
            exact = canonical(a['prompt']) == canonical(b['prompt'])
            if exact or similarities[i,j] >= .8:
                pairs.append(dict(prior_group=a['prompt_group'], candidate_group=b['prompt_group'],
                                  prior_prompt=a['prompt'], candidate_prompt=b['prompt'],
                                  whitespace_case_equivalent=exact, cosine=float(similarities[i,j])))
    report = dict(status='lexical_candidate_screen_not_semantic_independence_certification',
                  threshold=.8, threshold_fixed_before_screen=True,
                  rule='joint char_wb TF-IDF 3-5 lowercase; whitespace/case exact comparison',
                  previous_source_groups=len(old), candidate_groups=len(new),
                  flagged_candidate_groups=len({r['candidate_group'] for r in pairs}),
                  exact_pairs=sum(r['whitespace_case_equivalent'] for r in pairs),
                  pairs=pairs, rating_values_decoded=False,
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  input_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.prompts, source)})
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k:v for k,v in report.items() if k != 'pairs'} | {'candidate_pairs':len(pairs)}))


if __name__ == '__main__':
    main()
