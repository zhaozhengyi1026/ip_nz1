"""Read-only check of repository entry points and local private-data placement."""
import argparse
import json
from pathlib import Path

ROOT_FILES={'.gitignore','.gitattributes','AGENTS.md','README.md','plan.md','requirements-analysis.txt'}
ROOT_DIRS={'.git','.pytest_cache','.tools','data','docs','external','research','scripts','superpod','Temp','tests',
    'human_on_demand_defense','human_on_demand_defense_codexppt_final'}


def problems(root):
    errors=[]
    for entry in root.iterdir():
        allowed=ROOT_DIRS if entry.is_dir() else ROOT_FILES
        if entry.name not in allowed:errors.append('unexpected root entry: '+entry.name)
    for required in ('AGENTS.md','docs/local_file_rules.md','docs/local_workspace_index.md'):
        if not (root/required).is_file():errors.append('missing rule/navigation file: '+required)
    return errors


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args();errors=problems(args.root)
    print(json.dumps(dict(passed=not errors,errors=errors,scope='root entry layout and rules only; not full historical path audit')))
    if errors:raise SystemExit(1)


if __name__=='__main__':main()
