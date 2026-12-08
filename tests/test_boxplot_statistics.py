import json
from pathlib import Path
import numpy as np
import pytest
from tilesig import annotations_extra

FIXTURES=json.loads((Path(__file__).resolve().parents[1]/'validation/r-boxplot-statistics.json').read_text())


@pytest.mark.parametrize('name',list(FIXTURES))
def test_boxplot_hinges_whiskers_and_outliers_match_local_r(name):
    fixture=FIXTURES[name]
    assert hasattr(annotations_extra,'_boxplot_statistics')
    stats,outliers=annotations_extra._boxplot_statistics(fixture['input'])
    np.testing.assert_allclose(stats,fixture['stats'])
    np.testing.assert_array_equal(outliers,fixture['out'])
