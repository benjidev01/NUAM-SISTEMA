import json
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name('factors.json').read_text(encoding='utf-8'))
MARKETS = tuple(CATALOG['markets'])
FACTOR_NAMES = [factor['name'] for factor in CATALOG['factors']]
