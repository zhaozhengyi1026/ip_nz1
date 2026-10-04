"""Process-only Torch2.4 adapter: permit disabled GQA, reject enabled GQA."""


def wrap_sdpa(original, state):
    def compatible(query, key, value, *args, enable_gqa=False, **kwargs):
        if enable_gqa is not False:
            raise ValueError('Torch2.4 compatibility adapter does not implement GQA')
        if query.shape[-3] != key.shape[-3] or key.shape[-3] != value.shape[-3]:
            raise ValueError('adapter requires equal query/key/value head counts')
        state['calls'] += 1
        return original(query,key,value,*args,**kwargs)
    return compatible


def install():
    import torch
    if not torch.__version__.startswith('2.4.'):
        raise ValueError('adapter is restricted to tested Torch2.4')
    state = dict(calls=0,enabled_gqa_supported=False,process_only=True)
    torch.nn.functional.scaled_dot_product_attention = wrap_sdpa(
        torch.nn.functional.scaled_dot_product_attention,state)
    return state
