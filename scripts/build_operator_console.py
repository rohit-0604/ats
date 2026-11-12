"""Compile the native-DOM TypeScript presentation layer, without package installs."""
import argparse,json,subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--typescript',type=Path,default=root/'tmp/api-run-20261110/qualification/typescript')
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
metadata=json.loads((args.typescript/'package.json').read_bytes())
if metadata['name']!='typescript' or metadata['version']!='5.9.3':raise SystemExit('TypeScript 5.9.3 required')
command=['node',str(args.typescript/'lib/tsc.js'),'-p',str(root/'app/operator_frontend/tsconfig.json')]
if args.check:command.append('--noEmit')
raise SystemExit(subprocess.run(command,cwd=root,check=False).returncode)
