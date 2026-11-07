"""Local document/identity checks; no URL fetching or publication."""
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
O_ONLY = {1, 2, 3, 11, 12, 13, 14, 35, 36}
OI = {4, 5, 6, 7, 8, 9, 10, 15, 16, 17, 25, 27, 29, 30, 31, 32, 33, 34, 37}
I_ONLY = {18, 19, 20, 21, 22, 23, 24, 26, 28, 39}
CAPS = {'MODEL','FRAMEWORK','DIAG','OBS','EVAL','MANUAL','AUTHENV','HITL','PORT','LAB','SHOWCASE',
        'EFFICIENCY','WORKFLOW','EXT','DATA','COVERAGE','POM','EXEC','RECOVERY'}


def validate_inventory():
    specification = (ROOT/'docs/M5_ISOLATED_WORKER.md').read_text(encoding='utf-8')
    decisions = re.findall(r'^\| (M5-D\d\d) ',specification,re.M)
    if decisions != [f'M5-D{index:02}' for index in range(1,13)]:
        raise AssertionError('M5 decisions changed')
    rows = re.findall(r'^\| M5-AC-.*$',specification,re.M)
    ids = [row.split('|')[1].strip() for row in rows]
    if ids != [f'M5-AC-{index:02}' for index in range(1,41)]:
        raise AssertionError('M5 acceptance families changed')
    for index,row in enumerate(rows,1):
        expected = 'O' if index in O_ONLY else 'O+I' if index in OI else 'I' if index in I_ONLY else 'L' if index==38 else 'O+I+L'
        if row.split('|')[3].split(';')[0].strip() != expected:
            raise AssertionError('M5 phase boundary changed')
    roadmap = (ROOT/'docs/ROADMAP.md').read_text(encoding='utf-8')
    owners = re.findall(r'^\| \[CAP-([A-Z]+)\]',roadmap,re.M)
    if len(owners) != 19 or set(owners) != CAPS:
        raise AssertionError('Delivery owner lost or duplicated')
    return {'decisions':len(decisions),'acceptance_families':len(rows),'O_portions':29,'delivery_owners':len(owners)}


def anchors(path):
    text = path.read_text(encoding='utf-8')
    result = set(re.findall(r'\bid=["\']([^"\']+)["\']',text))
    occurrences = {}
    for title in re.findall(r'^#{1,6}\s+(.+?)\s*#*\s*$',text,re.M):
        slug = re.sub(r'[^\w -]','',title.lower()).replace(' ','-')
        occurrence = occurrences.get(slug,0)
        occurrences[slug] = occurrence+1
        result.add(slug + (f'-{occurrence}' if occurrence else ''))
    return result


def validate_links():
    paths = [ROOT/'README.md',ROOT/'AGENTS.md',*sorted((ROOT/'docs').rglob('*.md'))]
    link_count, anchor_count = 0, 0
    errors = []
    for path in paths:
        text = path.read_text(encoding='utf-8')
        for target in re.findall(r'\[[^\]]*\]\(([^\n)]+)\)',text):
            target = target.strip().strip('<>')
            if urlsplit(target).scheme:
                continue
            link, _, fragment = target.partition('#')
            resolved = (path.parent/unquote(link)).resolve() if link else path
            link_count += 1
            if not resolved.is_file():
                errors.append(f'{path.relative_to(ROOT)}: missing {target}')
                continue
            if fragment:
                anchor_count += 1
                if re.fullmatch(r'L\d+(?:-L\d+)?',fragment):
                    continue
                if resolved.suffix == '.md' and unquote(fragment) not in anchors(resolved):
                    errors.append(f'{path.relative_to(ROOT)}: missing anchor {target}')
    if errors:
        raise AssertionError('\n'.join(errors))
    return {'markdown_files':len(paths),'local_links':link_count,'anchor_references':anchor_count}


if __name__ == '__main__':
    print(json.dumps({**validate_inventory(),**validate_links()},sort_keys=True))
