"""Score manually labeled TF-IDF versus semantic retrieval.

Instructions:
1. Open search_comparison_results.csv and fill 'Relevant (1 or 0)' for every row.
2. Save the CSV next to this script.
3. Run: python score_search_comparison.py

For fair P@5, unreturned ranks are counted as nonrelevant, while unlabeled
retrieved rows STOP scoring rather than being mistaken for nonrelevance.
"""
import csv
from pathlib import Path

INPUT = Path(__file__).with_name('search_comparison_results.csv')
OUTPUT = Path(__file__).with_name('search_comparison_scored.csv')
TOP_K = 5

if not INPUT.is_file():
    raise SystemExit(f'Missing input CSV: {INPUT}')

with INPUT.open('r', newline='', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

field = 'Relevant (1 or 0)'
missing = [f"query {r['Query Number']} / {r['Method']} / rank {r['Rank']} / {r['Book Title']}"
           for r in rows if str(r[field]).strip() not in ('0', '1')]
if missing:
    print(f'Scoring NOT YET POSSIBLE: {len(missing)} retrieved rows need 0/1 labels.')
    print('Examples:')
    for item in missing[:8]:
        print(' -', item)
    print('Open the input CSV, complete the last column, save, and rerun.')
    raise SystemExit(1)

by_query = {}
for r in rows:
    k = (int(r['Query Number']), r['Query'], r['Method'])
    by_query.setdefault(k, []).append(r)

results = []
for (num, query, method), group in sorted(by_query.items()):
    ranks = [int(r['Rank']) for r in group]
    if len(group) > TOP_K or len(set(ranks)) != len(ranks) or any(x < 1 or x > TOP_K for x in ranks):
        raise SystemExit(f'Invalid ranks for query {num}, {method}: {ranks}')
    relevant = sum(int(r[field]) for r in group)
    results.append({'Query Number': num, 'Query': query, 'Method': method,
                    'Retrieved': len(group), 'Relevant': relevant,
                    'Precision@5': f'{relevant / TOP_K:.3f}',
                    'Coverage@5': f'{len(group) / TOP_K:.3f}'})

with OUTPUT.open('w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    writer.writeheader()
    writer.writerows(results)

for method in ('TF-IDF', 'Semantic'):
    m = [r for r in results if r['Method'] == method]
    print(f'{method}: {len(m)} queries; '
          f'mean Precision@5={sum(float(r["Precision@5"]) for r in m)/len(m):.1%}; '
          f'coverage@5={sum(float(r["Coverage@5"]) for r in m)/len(m):.1%}')
print(f'Scored report: {OUTPUT}')
