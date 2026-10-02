"""Re-fit development-only maps and verify all three new test channels."""
import hashlib
import json
from build_resource_template_freeze import BASE, ROOT
from build_exploratory_selection_freeze import read
from atomic_availability import unavailable_reasons
from calibrate_automatic_features import fit_isotonic, predict
from exploratory_channel_identity import verify_binding


def main():
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest = ROOT / 'research/artifacts/evalmuse_replacement_development_400_manifest.csv'
    labels_path = ROOT / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv'
    ids, labels = read(manifest), read(labels_path)
    if len(ids) != 400 or set(ids) != set(labels):
        raise ValueError('development IDs mismatch')
    checked = 0
    for family, kind in (('qwen', 'holistic'), ('gemma', 'holistic'), ('qwen', 'atomic')):
        stem = family + '-verification' + ('-atomic' if kind == 'atomic' else '')
        filename = family + '-verification-' + kind + '.json'
        dev_path, test_path = [BASE / p / filename for p in ('development', 'test')]
        dev, test = [json.loads(p.read_text(encoding='utf-8')) for p in (dev_path, test_path)]
        receipt = json.loads((BASE / (stem+'-calibration.json')).read_text(encoding='utf-8'))
        if receipt['source_artifact_sha256'] != digest(dev_path) or receipt['development_manifest_sha256'] != digest(manifest) or receipt['development_labels_sha256'] != digest(labels_path) or receipt['test_labels_read'] is not False:
            raise ValueError('calibration provenance mismatch')
        verify_binding(receipt, dev)
        verify_binding(receipt, test)
        if [r['sample_id'] for r in dev['results']] != list(ids) or dev['failures'] or test['failures']:
            raise ValueError('incomplete or unsuccessful output')
        available = [r for r in dev['results'] if kind != 'atomic' or not unavailable_reasons(r)]
        raw = lambda r: r['atomic_mean_raw'] if kind == 'atomic' else r['normalized_yes_probability']
        model = fit_isotonic([raw(r) for r in available],
                             [float(labels[r['sample_id']]['human_score_01']) for r in available])
        if model != receipt['model'] or receipt['fit_rows'] != len(available) or receipt['unavailable_rows'] != 400-len(available):
            raise ValueError('development mapping rebuild mismatch')
        rows = read(BASE / (stem+'-test-calibrated.csv'))
        if len(rows) != 2600 or {r['sample_id'] for r in test['results']} != set(rows) or len(test['results']) != 2600:
            raise ValueError('test ID mismatch')
        for result in test['results']:
            row = rows[result['sample_id']]
            missing = kind == 'atomic' and bool(unavailable_reasons(result))
            if row['available'] != str(not missing):
                raise ValueError('availability mismatch')
            if missing:
                if row['raw_score'] or row['calibrated_score']:
                    raise ValueError('fabricated missing score')
            elif abs(float(row['raw_score'])-raw(result)) > 1e-12 or abs(float(row['calibrated_score'])-predict(model, raw(result))) > 1e-12:
                raise ValueError('test mapping mismatch')
            checked += 1
    print(json.dumps(dict(valid=True, calibrated_test_rows=checked, development_maps_rebuilt=3,
                          test_labels_read=False)))


if __name__ == '__main__':
    main()
