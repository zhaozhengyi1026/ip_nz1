"""Freeze a bounded, purpose-designed T2I panel before generation or annotation."""
import argparse
import hashlib
import json
from pathlib import Path

PROMPTS = [
    ('count','A studio photograph of exactly four yellow lemons on a plain white plate. No other fruit.'),
    ('count','A simple illustration of exactly two black cats and exactly one white dog on a green lawn.'),
    ('attribute_binding','A red bicycle beside a blue motorcycle on an empty street in daylight.'),
    ('attribute_binding','A yellow ceramic bowl containing green grapes beside a purple ceramic bowl containing orange carrots.'),
    ('spatial_relation','A green cube to the left of a red sphere, with a blue cylinder behind both, on a white surface.'),
    ('spatial_relation','A brown teddy bear inside an open cardboard box, with a yellow ball outside the box to its right.'),
    ('text','A front-facing shop sign displaying exactly the uppercase English word "OPEN" in black letters on a white background.'),
    ('text','A minimalist poster with exactly the uppercase English words "BLUE MOON" on two separate lines, BLUE above MOON.'),
    ('exclusion','A studio photograph of one blue ceramic teapot without a handle, on a plain white table.'),
    ('exclusion','An illustration of a red bicycle with no pedals, standing alone against a plain beige background.'),
    ('style','A watercolor painting of a lighthouse on a rocky coast at sunset, with visibly soft watercolor washes.'),
    ('style','A black-and-white pencil drawing of a single oak tree, with visible pencil hatching and no color.')]


def build_panel():
    rows = [dict(prompt_id=f'p{i:02d}',category=category,prompt=prompt)
            for i,(category,prompt) in enumerate(PROMPTS,1)]
    return dict(status='post_reveal_purpose_designed_exploratory_panel',prompts=rows,seeds=[6910,6911],
        model_outputs_expected=24,models_expected=2,total_images_expected=48,
        selection_rule='fixed twelve author-written prompts, two per category; not benchmark representative',
        existing_flux_smoke_image_excluded=True,prompt_rewriting=False,
        human_labels_available=False,
        annotation_gate='blind model/seed identity; score prompt compliance separately from aesthetic quality; retain all failures',
        inference=dict(width=1024,height=1024,flux_steps=4,ming_steps=12,guidance_scale=1.0),
        models=dict(flux2=dict(model='black-forest-labs/FLUX.2-klein-4B',revision='e7b7dc27f91deacad38e78976d1f2b499d76a294'),
                    ming=dict(model='inclusionAI/Ming-Image-0.1-Design',revision='208087ada1486931692c1896f38d4cd16ff3df82')))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    with args.output.open('x',encoding='utf-8') as handle: json.dump(build_panel(),handle,indent=2)
    print(json.dumps(dict(prompt_count=12,total_images=48,sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__ == '__main__': main()
