"""Summarize recorded outcomes by game, cartridge or reference comparison."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIORITY = ('ending', 'result', 'draw', 'loss', 'halt', 'milestone', 'miss', 'review')


def count_outcomes(rows, field):
    outcomes = defaultdict(list)
    for row in rows:
        outcomes[row[field]].append(row['status'])
    return Counter(min(statuses, key=PRIORITY.index) for statuses in outcomes.values())


def group_misses(rows, comparisons):
    """Classify only games whose strongest outcome is a missed goal."""
    by_route = {row['route']: row for row in comparisons}
    games = defaultdict(list)
    for row in rows:
        games[row['game']].append(row)
    for game, routes in sorted(games.items()):
        if min((r['status'] for r in routes), key=PRIORITY.index) != 'miss':
            continue
        refs = [by_route[r['route']] for r in routes if r['route'] in by_route]
        if not refs:
            group = 'no comparison'
        elif any(int(r['neither']) for r in refs):
            group = 'differed from both'
        elif any(int(r['inconclusive']) == 0 for r in refs):
            group = 'matched a reference throughout a route'
        else:
            group = 'partly inconclusive'
        yield game, group


def summarize(rows):
    counts = count_outcomes(rows, 'game')
    draws = 'draw' if counts['draw'] == 1 else 'draws'
    losses = 'loss' if counts['loss'] == 1 else 'losses'
    pending = ""
    if counts['review']:
        pending = f" We still need to review {counts['review']}."
    return (f"We tried {len(rows):,} distinct controller recordings on {sum(counts.values()):,} games.\n"
            f"We reviewed endings in {counts['ending']} games and match, race or score outcomes "
            f"in {counts['result']} more.\n"
            f"Other completed matches included {counts['draw']} {draws} and {counts['loss']} {losses}.\n"
            f"We recorded milestones in {counts['milestone']} games. The recordings missed their targets in\n"
            f"{counts['miss']} games and the CPU halted in {counts['halt']}.{pending}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--update', action='store_true')
    action.add_argument('--by-cartridge', action='store_true',
                        help='count distinct cartridge payloads in both route manifests')
    action.add_argument('--misses', action='store_true',
                        help='group missed games by the available reference comparisons')
    args = parser.parse_args()
    with (ROOT/'tests/playthroughs.csv').open() as file:
        rows = list(csv.DictReader(file))
    if args.misses:
        with (ROOT/'docs/route-comparisons.csv').open() as file:
            groups = Counter(group for _, group in group_misses(rows, csv.DictReader(file)))
        for group, count in groups.most_common():
            print(f"{count:5} {group}")
        return
    if args.by_cartridge:
        with (ROOT/'tests/variant_routes.csv').open() as file:
            rows.extend(csv.DictReader(file))
        counts = count_outcomes(rows, 'cart_sha256')
        print(f"{len(rows):,} runs on {sum(counts.values()):,} distinct cartridge payloads")
        for status in PRIORITY:
            print(f"{counts[status]:5} {status}")
        return
    summary = summarize(rows)
    print(summary)
    if args.update:
        path = ROOT/'docs/playthroughs.md'
        heading, body = path.read_text().split('\n\n', 1)
        _, rest = body.split('\nWe count each game', 1)
        path.write_text(heading+'\n\n'+summary+'\nWe count each game'+rest)


if __name__ == '__main__':
    main()
