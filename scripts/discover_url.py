"""Prepare, execute once with exact local operator approval, or inspect evidence.

No legacy configuration or browser process is imported/launched for prepare/inspect.
"""
from __future__ import annotations
import argparse
import importlib.metadata
import json
from pathlib import Path
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.baseline_contracts import canonical_bytes, parse_json, validate_model
from app.browser_discovery_contracts import BrowserDiscoveryPacketV1, BrowserDiscoveryResultV1, URLDiscoveryScopeV1
from app.core.baseline_files import read_bounded, write_export
from app.core.url_discovery import SOURCES, contained_file, execute, file_digest


def prepare(scope_path, fixture_path, output_dir):
    scope = validate_model(URLDiscoveryScopeV1, parse_json(read_bounded(scope_path)))
    # Known installed package's browser metadata; no launch, install or network.
    from playwright._impl._driver import compute_driver_executable
    _, cli = compute_driver_executable()
    browsers = json.loads((Path(cli).parent/'browsers.json').read_text(encoding='utf-8'))
    revision = next(b['revision'] for b in browsers['browsers'] if b['name']=='chromium')
    import os
    executable = Path(os.environ['LOCALAPPDATA'])/'ms-playwright'/f'chromium-{revision}'/'chrome-win64'/'chrome.exe'
    routes = parse_json(read_bounded(fixture_path))
    if set(routes) != set(scope.navigation_paths + scope.read_paths):
        raise ValueError('fixture paths differ from reviewed scope')
    packet = validate_model(BrowserDiscoveryPacketV1, dict(schema_version=1, run_id=str(uuid4()), scope=scope,
        source_hashes={p:file_digest(contained_file(p)) for p in SOURCES},
        playwright_version=importlib.metadata.version('playwright'), browser_executable=str(executable),
        browser_sha256=file_digest(executable), fixture_routes=routes,
        fixture_source_hashes={p:file_digest(contained_file(p)) for p in set(routes.values())}))
    write_export(Path(output_dir)/'packet.json', canonical_bytes(packet))
    return dict(packet_digest=file_digest(Path(output_dir)/'packet.json'), run_id=packet.run_id,
                playwright_version=packet.playwright_version, scope=scope.model_dump(mode='json'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest='action', required=True)
    prep = actions.add_parser('prepare'); prep.add_argument('--scope',required=True); prep.add_argument('--fixture',required=True); prep.add_argument('--out',required=True)
    run = actions.add_parser('run'); run.add_argument('--packet',required=True); run.add_argument('--approval',required=True); run.add_argument('--out',required=True)
    inspect = actions.add_parser('inspect'); inspect.add_argument('--result',required=True)
    args=parser.parse_args()
    if args.action=='prepare':
        value=prepare(args.scope,args.fixture,args.out)
    elif args.action=='run':
        result=execute(args.packet,args.approval,args.out)
        value=dict(status=result['status'],counts=result['counts'],report=str(Path(args.out)/'report.html'))
    else:
        result=validate_model(BrowserDiscoveryResultV1,parse_json(read_bounded(args.result)))
        value=dict(status=result.status,counts=result.counts,unknowns=result.unknowns)
    print(json.dumps(value,indent=2))


if __name__=='__main__':
    try:
        main()
    except Exception:
        print('{"error":"DISCOVERY_COMMAND_FAILED_NO_RETRY"}')
        sys.exit(1)
