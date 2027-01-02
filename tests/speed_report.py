"""Recompute the native speed standings from saved trials without any ROMs."""
import argparse
import csv
from math import isfinite
from pathlib import Path
from statistics import geometric_mean, median

from speed_suite import games


def standings(path):
    expected = {row['game']: row['script'] for row in games()}
    rates = {}
    with path.open(encoding='utf-8', newline='') as f:
        rows = csv.DictReader(f)
        columns = [k for k in rows.fieldnames or [] if k.startswith('fps_')]
        if not columns or columns != [f'fps_{i+1}' for i in range(len(columns))]:
            raise ValueError('Missing trial columns')
        for row in rows:
            label, game = row['emulator'], row['game']
            scores = rates.setdefault(label, {})
            if (not label or game not in expected or game in scores or
                    row['script'] != expected[game] or row['frames'] != '1500'):
                raise ValueError(f'Unexpected entry for {label}, {game}')
            trials = [float(row[k] or 'nan') for k in columns]
            saved = float(row['median_fps'])
            # The CSV rounds both the trials and the median to 0.001 FPS.
            # With an even trial count the two middle values can round in
            # the same direction. Use the separately rounded median.
            if (not all(isfinite(v) and v > 0 for v in trials) or
                    not isfinite(saved) or saved <= 0 or abs(saved - median(trials)) > 0.000501):
                raise ValueError(f'Invalid trials for {label}, {game}')
            scores[game] = saved
    if len(rates) < 2 or any(scores.keys() != expected.keys() for scores in rates.values()):
        raise ValueError('Expected all 50 games for every engine')
    if len(columns) % len(rates):
        raise ValueError('Incomplete rotation of the engines')
    result = []
    for label, scores in rates.items():
        rivals = [other for name, other in rates.items() if name != label]
        wins = sum(scores[g] > max(other[g] for other in rivals) for g in expected)
        result.append((label, geometric_mean(scores.values()), wins))
    return sorted(result, key=lambda row: -row[1])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path, nargs='?',
                   default=Path(__file__).resolve().parents[1]/'docs/head-to-head.csv')
    for name, fps, wins in standings(p.parse_args().csv):
        print(f'{name:<28} {fps:>10,.2f} FPS   {wins:>2}/50 wins')
