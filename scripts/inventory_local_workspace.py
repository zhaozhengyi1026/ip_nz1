"""Inventory local paths and disk usage without reading file contents.

The detailed inventory stays under ignored Temp: names can reveal private input
or browser-session metadata. Junctions/symlinks are listed but never followed.
"""
import argparse
import csv
import datetime as dt
import json
import os
from pathlib import Path


def classify(relative):
    first=relative.split('/')[0]
    categories={'.git':'git_history','.tools':'local_tools','data':'private_data',
        'external':'external_sources','research':'research_deliverables','scripts':'source_code',
        'tests':'tests','superpod':'cluster_launchers','human_on_demand_defense':'legacy_slide_workspace',
        'human_on_demand_defense_codexppt_final':'proposal_deliverables','.pytest_cache':'legacy_test_cache'}
    if first=='Temp':
        parts=relative.split('/')
        if len(parts)>1 and parts[1] in ('admin','archives','runs','cache','envs'):return 'temp_'+parts[1]
        if len(parts)>1 and 'venv' in parts[1]:return 'legacy_environment'
        return 'legacy_temp_preserved'
    return categories.get(first,'root_entry')


def scan(root,excluded_output):
    records=[];errors=[];pending=[root]
    while pending:
        directory=pending.pop()
        try:
            with os.scandir(directory) as iterator:
                for entry in iterator:
                    path=Path(entry.path)
                    if path==excluded_output:continue
                    relative=path.relative_to(root).as_posix()
                    try:
                        linked=entry.is_symlink() or (hasattr(path,'is_junction') and path.is_junction())
                        if linked:
                            records.append(dict(path=relative,kind='link_not_followed',bytes=0,category=classify(relative)))
                        elif entry.is_dir(follow_symlinks=False):pending.append(path)
                        else:
                            records.append(dict(path=relative,kind='file',bytes=entry.stat(follow_symlinks=False).st_size,
                                category=classify(relative)))
                    except OSError as error:errors.append(dict(path=relative,error=str(error)))
        except OSError as error:errors.append(dict(path=directory.relative_to(root).as_posix(),error=str(error)))
    return sorted(records,key=lambda r:r['path']),errors


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    output=args.output.resolve();temp=(root/'Temp').resolve()
    if output==temp or temp not in output.parents:raise ValueError('inventory must be below workspace Temp')
    if output.exists():raise FileExistsError(output)
    records,errors=scan(root,output)
    output.mkdir(parents=True)
    with (output/'files.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=('path','kind','bytes','category'));writer.writeheader();writer.writerows(records)
    by_root={};by_category={}
    for row in records:
        for table,key in ((by_root,row['path'].split('/')[0]),(by_category,row['category'])):
            target=table.setdefault(key,dict(files=0,bytes=0,links_not_followed=0))
            target['files']+=row['kind']=='file';target['bytes']+=row['bytes']
            target['links_not_followed']+=row['kind']=='link_not_followed'
    report=dict(created_at=dt.datetime.now(dt.timezone.utc).isoformat(),workspace=str(root),
        file_contents_read=False,links_followed=False,total_files=sum(r['kind']=='file' for r in records),
        total_logical_bytes=sum(r['bytes'] for r in records),by_root=by_root,by_category=by_category,
        scan_errors=errors,detailed_inventory_private=True,
        size_definition='logical file bytes, not allocated disk blocks; links are not followed')
    with (output/'summary.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
    print(json.dumps({k:report[k] for k in ('total_files','total_logical_bytes','scan_errors')}))


if __name__=='__main__':main()
