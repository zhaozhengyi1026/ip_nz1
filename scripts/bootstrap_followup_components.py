"""Paired bootstrap using frozen lexical components, not raw prompt IDs."""
try:
    from .bootstrap_exploratory_sensitivity import paired
except ImportError:
    from bootstrap_exploratory_sensitivity import paired


def paired_components(features, labels, manifest, selected_a, selected_b, replicates=2000, seed=6910):
    if set(features)!=set(manifest) or not features:
        raise ValueError('manifest must cover exactly the bootstrap pool')
    group_mapping = {}
    remapped = {}
    for sid, row in features.items():
        source = manifest[sid]
        component = source.get('bootstrap_component')
        if not isinstance(component,str) or not component.startswith('lexical_'):
            raise ValueError('frozen lexical component required')
        group = source['prompt_group']
        if row['prompt_group']!=group:
            raise ValueError('feature/manifest prompt mismatch')
        if group in group_mapping and group_mapping[group]!=component:
            raise ValueError('one prompt cannot span bootstrap components')
        group_mapping[group]=component
        # Copy only in memory; preserve all original features and frozen target.
        remapped[sid]={**row,'prompt_group':component}
    result = paired(remapped,labels,selected_a,selected_b,replicates=replicates,seed=seed)
    result['cluster_unit']='frozen_lexical_component'
    result['unique_prompt_groups']=len(group_mapping)
    result['grouping_scope']='declared lexical rule, not semantic certification'
    return result
