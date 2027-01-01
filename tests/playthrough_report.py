"""Print the distinct game tally or update the summary in docs/playthroughs.md."""
import argparse
from collections import Counter, defaultdict
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PRIORITY = ('ending', 'result', 'draw', 'loss', 'halt', 'miss', 'milestone', 'review')


def summarize(rows):
    outcomes = defaultdict(list)
    for row in rows:
        outcomes[row['game']].append(row['status'])
    counts = Counter(min(statuses, key=PRIORITY.index) for statuses in outcomes.values())
    draws = 'draw' if counts['draw'] == 1 else 'draws'
    losses = 'loss' if counts['loss'] == 1 else 'losses'
    return (f"We tried {len(rows):,} distinct controller recordings on {len(outcomes):,} games.\n"
            f"We reviewed endings in {counts['ending']} games and match, race or score outcomes "
            f"in {counts['result']} more.\n"
            f"Other completed matches included {counts['draw']} {draws} and {counts['loss']} {losses}.\n"
            f"Another {counts['milestone']} reached a milestone short of a full ending. "
            f"Of the rest, {counts['miss']} missed a target,\n"
            f"{counts['halt']} halted and {counts['review']} still need review.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update', action='store_true')
    args = parser.parse_args()
    with (ROOT/'tests/playthroughs.csv').open() as file:
        summary = summarize(list(csv.DictReader(file)))
    print(summary)
    if args.update:
        path = ROOT/'docs/playthroughs.md'
        heading, body = path.read_text().split('\n\n', 1)
        _, rest = body.split('\nWe count each game', 1)
        path.write_text(heading+'\n\n'+summary+'\nWe count each game'+rest)


if __name__ == '__main__':
    main()
