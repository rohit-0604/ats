"""Read-only repository inventory and reviewable cache-retention manifest.

No application imports, provider calls, package installs, moves or deletion.
Output belongs in ignored artifacts/; source and runtime evidence stay in place.
"""
from __future__ import annotations

import argparse
import collections
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import time

RETAINED_ROOTS = {'tmp', 'temp', 'artifacts', 'cache', 'memory', 'output', 'monitoring'}
DEPENDENCIES = {'.venv', 'venv', 'env', 'node_modules'}
REFERENCE_SUFFIXES = {'.json', '.jsonl', '.md', '.txt', '.py', '.ts', '.mjs', '.ps1', '.toml', '.yaml', '.yml', '.db', '.sqlite', '.sqlite3'}


def digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): h.update(block)
    return h.hexdigest()


class Allocation:
    """FILE_STANDARD_INFO.AllocationSize, not rounded logical file length."""
    def __init__(self):
        self.method = 'stat_blocks' if os.name != 'nt' else 'windows_file_standard_info'
        if os.name != 'nt': return
        from ctypes import wintypes
        class StandardInfo(ctypes.Structure):
            _fields_ = [('allocation', ctypes.c_longlong), ('end', ctypes.c_longlong),
                       ('links', wintypes.DWORD), ('delete_pending', ctypes.c_ubyte), ('directory', ctypes.c_ubyte)]
        self.info = StandardInfo
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateFileW.argtypes = [wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
        self.kernel.CreateFileW.restype = wintypes.HANDLE
        self.kernel.GetFileInformationByHandleEx.argtypes = [wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
        self.kernel.GetFileInformationByHandleEx.restype = wintypes.BOOL
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]

    def size(self, path: Path, stat) -> int | None:
        if os.name != 'nt': return getattr(stat, 'st_blocks', 0) * 512 if hasattr(stat, 'st_blocks') else None
        handle = self.kernel.CreateFileW('\\\\?\\' + str(path), 0x80, 7, None, 3, 0x200000, None)
        if handle == ctypes.c_void_p(-1).value: return None
        try:
            info = self.info()
            return info.allocation if self.kernel.GetFileInformationByHandleEx(handle,1,ctypes.byref(info),ctypes.sizeof(info)) else None
        finally: self.kernel.CloseHandle(handle)


def git_paths(root: Path, *args) -> set[str]:
    raw = subprocess.run(['git', *args, '-z'],cwd=root,capture_output=True,check=True).stdout
    return {v.decode('utf-8') for v in raw.split(b'\0') if v}


def category(name: str, status: str) -> str:
    p = Path(name); parts = p.parts
    if parts[0] == '.git': return 'git_metadata'
    if '__pycache__' in parts or p.suffix in ('.pyc','.pyo'): return 'bytecode_cache'
    if status == 'tracked':
        if parts[0] == 'tests': return 'test_fixtures' if 'fixtures' in parts else 'tests'
        if parts[0] == 'examples': return 'curated_examples'
        if parts[0] == 'docs' or p.suffix in ('.md','.docx'): return 'documentation'
        if parts[0] in ('app','scripts','prompts') or p.suffix == '.py': return 'source'
        return 'tracked_configuration'
    if any(part in DEPENDENCIES for part in parts): return 'installed_dependencies'
    if p.suffix.lower() in ('.zip','.7z','.tar','.tgz','.gz'): return 'archives'
    if p.suffix.lower() in ('.db','.sqlite','.sqlite3') or re.search(r'\.(db|sqlite3?)-(wal|shm|journal)$',name): return 'runtime_databases'
    if parts[0] in ('output','monitoring') or 'test-results' in parts or 'playwright-report' in parts or parts[:2] == ('playwright_project','tests'): return 'generated_artifacts'
    if parts[0] in ('tmp','temp','artifacts'): return 'ignored_development_and_evidence'
    return 'other_untracked_or_ignored'


def cache_state(path: Path, source: Path) -> str:
    with path.open('rb') as stream:header=stream.read(16)
    if len(header) != 16 or header[:4] != importlib.util.MAGIC_NUMBER: return 'stale_version_or_header'
    flags = struct.unpack('<I',header[4:8])[0]
    if flags & ~3: return 'unknown_header'
    if flags & 1:
        # Unchecked hash caches remain useful; do not infer staleness from metadata.
        if not flags & 2: return 'valid_unchecked_hash'
        return 'valid_hash' if header[8:] == importlib.util.source_hash(source.read_bytes()) else 'stale_source_hash'
    mtime,size = struct.unpack('<II',header[8:16]); st = source.stat()
    return 'valid_timestamp' if (mtime,size) == (int(st.st_mtime)&0xffffffff,st.st_size&0xffffffff) else 'stale_source_timestamp'


def inventory(root: Path, *, allocation=None, git=None) -> dict:
    started = time.perf_counter(); root = root.resolve(); git = git or git_paths
    tracked = git(root,'ls-files'); ignored = git(root,'ls-files','--others','--ignored','--exclude-standard')
    allocation = allocation or Allocation(); records=[]; skipped=[]; errors=[]; stack=[root]
    while stack:
        directory = stack.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                path=Path(entry.path); name=path.relative_to(root).as_posix()
                try:
                    st=entry.stat(follow_symlinks=False)
                    if entry.is_symlink() or getattr(st,'st_file_attributes',0)&1024: skipped.append(name);continue
                    if entry.is_dir(follow_symlinks=False): stack.append(path);continue
                    # Windows DirEntry.stat omits inode/link identity; do not
                    # mistake those zero placeholders for real hard links.
                    if not st.st_ino or not st.st_nlink:st=path.stat(follow_symlinks=False)
                    status='tracked' if name in tracked else 'ignored' if name in ignored else 'git_metadata' if name.startswith('.git/') else 'untracked'
                    records.append(dict(path=name,logical=st.st_size,allocated=allocation.size(path,st),
                        identity=(st.st_dev,st.st_ino) if st.st_ino else ('path',name),links=st.st_nlink,status=status,category=category(name,status)))
                except OSError as exc: errors.append(dict(path=name,errno=exc.errno))

    # Direct path/name references in tracked text and runtime metadata/stores.
    # Only cache filenames are retained, never source/model/credential content.
    references=collections.defaultdict(set); scanned=0
    for rec in records:
        path=root/rec['path']; parts=Path(rec['path']).parts
        if any(p in DEPENDENCIES or p=='__pycache__' for p in parts) or parts[0]=='.git':continue
        if path.suffix.lower() not in REFERENCE_SUFFIXES:continue
        if rec['status']!='tracked' and parts[0] not in RETAINED_ROOTS:continue
        try:
            with path.open('rb') as stream:
                tail=b''
                for block in iter(lambda:stream.read(1024*1024),b''):
                    data=tail+block
                    for hit in re.findall(rb'[A-Za-z0-9_][A-Za-z0-9_.-]*\.pyc',data):references[hit.decode().lower()].add(rec['path'])
                    tail=data[-4096:]
            scanned+=1
        except OSError as exc: errors.append(dict(path=rec['path'],errno=exc.errno,phase='references'))

    groups=collections.defaultdict(lambda:dict(files=0,logical_bytes=0,allocated_bytes=0,allocation_unknown=0))
    tops=collections.defaultdict(lambda:[0,0]); seen=set(); total_allocated=0; candidates=[]; cache_summary=collections.defaultdict(lambda:[0,0,0]); protected={}
    sizes=collections.defaultdict(list)
    for rec in records:
        name=rec['path']; path=root/name; parts=Path(name).parts; g=groups[rec['category']];g['files']+=1;g['logical_bytes']+=rec['logical']
        if rec['allocated'] is None:g['allocation_unknown']+=1
        else:
            g['allocated_bytes']+=rec['allocated']
            if rec['identity'] not in seen:total_allocated+=rec['allocated']
        seen.add(rec['identity']); top='/'.join(parts[:2]);tops[top][0]+=1;tops[top][1]+=rec['logical']
        if rec['logical']>=1024*1024 and parts[0]!='.git':sizes[rec['logical']].append(rec)
        if parts[0] in RETAINED_ROOTS and parts[0]!='artifacts':protected[name]=digest_file(path)
        if rec['category']!='bytecode_cache':continue
        if rec['status']=='tracked' or parts[0] in RETAINED_ROOTS or rec['links']!=1:state='protected_location_or_link'
        elif path.name.lower() in references:state='directly_referenced'
        else:
            try:source=Path(importlib.util.source_from_cache(str(path)))
            except ValueError:source=None
            if source is None or not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(root):state='unpaired_unknown'
            else:
                state=cache_state(path,source)
                # Keep useful valid bytecode; do not create huge per-file
                # manifests or rehash caches which are not deletion candidates.
                if state.startswith('stale_'):
                    candidates.append(dict(path=name,sha256=digest_file(path),source=source.relative_to(root).as_posix(),source_sha256=digest_file(source),
                        logical_bytes=rec['logical'],allocated_bytes=rec['allocated'],state=state,recommended_delete=True))
        cache_summary[state][0]+=1;cache_summary[state][1]+=rec['logical'];cache_summary[state][2]+=rec['allocated'] or 0

    duplicates=[]
    for size,values in sizes.items():
        if len(values)<2:continue
        hashes=collections.defaultdict(list)
        for rec in values:hashes[digest_file(root/rec['path'])].append(rec)
        for digest,items in hashes.items():
            if len(items)<2:continue
            duplicates.append(dict(sha256=digest,bytes_each=size,paths=[r['path'] for r in items],
                duplicate_logical_bytes=(len(items)-1)*size,retention='retain_pending_verified_reference_migration'))
    cache_names={Path(r['path']).name.lower() for r in records if r['category']=='bytecode_cache'}
    return dict(schema_version=1,root=str(root),operation='inventory_only',seconds=round(time.perf_counter()-started,3),
        file_count=len(records),logical_bytes=sum(r['logical'] for r in records),unique_file_allocated_bytes=total_allocated,
        allocation_method=allocation.method,allocation_unknown=sum(r['allocated'] is None for r in records),
        allocation_limits='File allocation only; directory/MFT overhead and Docker image/volume storage outside workspace excluded. Category allocation counts paths; global allocation deduplicates file identities.',
        git_counts=dict(collections.Counter(r['status'] for r in records)),categories=dict(groups),
        largest_directories=[dict(path=p,files=n,logical_bytes=b) for p,(n,b) in sorted(tops.items(),key=lambda v:v[1][1],reverse=True)[:30]],
        large_duplicate_groups=sorted(duplicates,key=lambda d:d['duplicate_logical_bytes'],reverse=True),
        cache_summary=dict(cache_summary),cache_candidates=candidates,reference_files_scanned=scanned,
        cache_reference_matches={n:sorted(p) for n,p in references.items() if n in cache_names},
        protected_file_hashes=protected,skipped_reparse_points=skipped,errors=errors,
        retention_policy='Never remove current workspace/receipt paths, databases, holds, original outputs, pinned assets or archives. Valid bytecode is recoverable but retained for development speed; only unreferenced source-paired stale caches are recommended for explicit deletion approval.')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[1];output=args.output.absolute()
    if not output.resolve().is_relative_to(root/'artifacts'):parser.error('output must be a fresh file under artifacts/')
    output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():parser.error('refuse to overwrite an inventory')
    result=inventory(root)
    with output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,separators=(',',':'),sort_keys=True)
    print(json.dumps({k:result[k] for k in ('file_count','logical_bytes','unique_file_allocated_bytes','allocation_unknown','git_counts','cache_summary','seconds')}))


if __name__=='__main__':main()
