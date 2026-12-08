"""Read explicit gene sets and show their distinct intersections."""
import json
import tilesig as ts
from _common import DATA, save

sets = json.loads((DATA / 'sets.json').read_text(encoding='utf-8'))
combinations = ts.make_comb_mat(sets, mode='distinct')
save(ts.UpSet(combinations, dpi=120), '09-upset')
