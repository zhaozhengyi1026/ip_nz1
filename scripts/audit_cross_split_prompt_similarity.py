"""Post-reveal label-free diagnostic; never changes the frozen split."""
import csv
import hashlib
import json
from pathlib import Path
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = [ROOT / 'research/artifacts' / name for name in
             ('evalmuse_replacement_development_400_manifest.csv','evalmuse_test_2600_manifest.csv')]
    pools = []
    for path in paths:
        with path.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        groups = {}
        for row in rows:
            if row['prompt_group'] in groups and groups[row['prompt_group']]['prompt'] != row['prompt']:
                raise ValueError('inconsistent prompt within group')
            groups[row['prompt_group']] = row
        pools.append(list(groups.values()))
    dev, test = pools
    transform = TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),lowercase=True)
    matrix = transform.fit_transform([r['prompt'] for r in dev+test])
    similarities = cosine_similarity(matrix[:len(dev)],matrix[len(dev):])
    canonical = lambda text: re.sub(r'\s+','',text.casefold())  # retain requested symbols
    pairs = []
    for i, a in enumerate(dev):
        for j, b in enumerate(test):
            exact = canonical(a['prompt']) == canonical(b['prompt'])
            if exact or similarities[i,j] >= .9:
                pairs.append(dict(development_group=a['prompt_group'],test_group=b['prompt_group'],
                                  development_prompt=a['prompt'],test_prompt=b['prompt'],
                                  whitespace_case_equivalent=exact, cosine_similarity=float(similarities[i,j])))
    receipt = dict(analysis_status='post_reveal_label_free_split_diagnostic',human_labels_read=False,
                   split_modified=False,development_groups=len(dev),test_groups=len(test),
                   exact_group_id_overlap=len({r['prompt_group'] for r in dev}&{r['prompt_group'] for r in test}),
                   diagnostic_threshold=.9,similarity='char_wb TF-IDF cosine, ngrams3–5, joint fit, lowercase',
                   pairs=pairs,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    output = ROOT / 'research/artifacts/cross_split_prompt_similarity_audit.json'
    with output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2,ensure_ascii=True)
    print(json.dumps(dict(candidate_pairs=len(pairs),whitespace_case_equivalent_pairs=sum(r['whitespace_case_equivalent'] for r in pairs),
                          test_groups_flagged=len({r['test_group'] for r in pairs}),split_modified=False)))


if __name__ == '__main__':
    main()
