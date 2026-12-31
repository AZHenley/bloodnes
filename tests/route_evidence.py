"""Summarize route_compare JSONL captures made with FCEUmm then Nestopia."""
import argparse
import csv
import json
from pathlib import Path
import sys

from playthroughs import HERE, traces


def counts(samples, frames):
    if len(samples) != 2 or any(set(core) != set(frames) for core in samples):
        raise ValueError('expected both reference cores at every checkpoint')
    row = dict(checkpoints=len(frames), both=0, fceumm_only=0, nestopia_only=0,
               neither=0, inconclusive=0, first_neither='')
    for n in frames:
        a, b = (core[n]['error'] for core in samples)
        if a == b == 0:
            row['both'] += 1
        elif a == 0:
            row['fceumm_only'] += 1
        elif b == 0:
            row['nestopia_only'] += 1
        elif a is None or b is None:
            row['inconclusive'] += 1
        else:
            row['neither'] += 1
            if not row['first_neither']:
                row['first_neither'] = n
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', nargs='+', type=Path)
    args = parser.parse_args()
    checks = traces(HERE/'route_checks.csv')
    rows = {}
    for path in args.captures:
        with path.open() as file:
            for line in file:
                record = json.loads(line)
                key = record['route']
                if key in rows or key not in checks:
                    parser.error(f'duplicate or unknown route {key}')
                if 'skipped' in record:
                    print(f"{key} skipped: {record['skipped']}", file=sys.stderr)
                    continue
                frames = [str(r['frames']) for r in checks[key]]
                rows[key] = dict(route=key, **counts(record['samples'], frames))
    if not rows:
        parser.error('no comparable routes')
    writer = csv.DictWriter(sys.stdout, list(next(iter(rows.values()))), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows[k] for k in sorted(rows))


if __name__ == '__main__':
    main()
