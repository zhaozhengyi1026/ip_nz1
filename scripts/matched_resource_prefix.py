"""Retrospective complete-prefix accounting, never a future-cost skipping oracle."""
import math


def finite_nonnegative(value):
    return not isinstance(value,bool) and isinstance(value,(float,int)) and math.isfinite(value) and value>=0


def allocate(blocks,cap,load_seconds=0.):
    if not finite_nonnegative(cap) or not finite_nonnegative(load_seconds):raise ValueError('invalid cap/loading cost')
    identities=[r['sample_id'] for r in blocks]
    if len(identities)!=len(set(identities)):raise ValueError('duplicate acquisition block')
    for block in blocks:
        if not finite_nonnegative(block['acquisition_seconds']):raise ValueError('invalid measured acquisition cost')
        if block['status'] not in ('success','failure','unavailable_frozen_questions'):raise ValueError('incomplete block not allocatable')
    if load_seconds>cap:
        return dict(visited_ids=[],acquired_ids=[],spent_seconds=0.,unused_seconds=cap,
                    load_affordable=False,load_charged_seconds=0.,next_block_cost=None,
                    floating_rounding_adjustment_seconds=0.)
    spent=load_seconds;visited=[];acquired=[];next_cost=None;rounding=0.
    for block in blocks:
        cost=block['acquisition_seconds']
        candidate=spent+cost
        if candidate>cap and not math.isclose(candidate,cap,rel_tol=1e-12,abs_tol=1e-12):
            next_cost=cost;break
        if candidate>cap:rounding+=candidate-cap
        spent=min(candidate,cap);visited.append(block['sample_id'])
        if block['status']=='success':acquired.append(block['sample_id'])
    return dict(visited_ids=visited,acquired_ids=acquired,spent_seconds=spent,unused_seconds=cap-spent,
                load_affordable=True,load_charged_seconds=load_seconds,next_block_cost=next_cost,
                floating_rounding_adjustment_seconds=rounding)


def common_caps(atomic_blocks,judge_blocks,atomic_load,judge_load):
    if [r['sample_id'] for r in atomic_blocks]!=[r['sample_id'] for r in judge_blocks]:raise ValueError('unmatched acquisition order')
    for blocks,load in ((atomic_blocks,atomic_load),(judge_blocks,judge_load)):
        allocate(blocks,sum(r['acquisition_seconds'] for r in blocks)+load,load)
    atomic=sum(r['acquisition_seconds'] for r in atomic_blocks)
    judge=sum(r['acquisition_seconds'] for r in judge_blocks)
    return dict(hot={str(fraction):fraction*min(atomic,judge) for fraction in (.25,.5,1.)},
                cold={str(fraction):fraction*min(atomic+atomic_load,judge+judge_load) for fraction in (.25,.5,1.)})
