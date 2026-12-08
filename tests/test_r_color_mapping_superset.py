"""Visible categorical levels and the complete mapping serve different purposes."""
import copy
import numpy as np
import pytest
import tilesig as ts


def test_full_colors_map_hidden_levels_without_expanding_default_legend(tmp_path):
    mapping=ts.ColorMapping(levels=['A'],colors=['red'],full_col={'A':'red','B':'blue'},name='Group')
    np.testing.assert_array_equal(mapping(['A','B'],bytes=True),[[255,0,0],[0,0,255]])
    assert list(mapping.levels)==['A']
    default=ts.color_mapping_legend(mapping)
    explicit=ts.color_mapping_legend(mapping,at=['B'],labels=['Hidden B'])
    default.save(tmp_path/'default.svg');explicit.save(tmp_path/'explicit.svg')
    assert '>A<' in (tmp_path/'default.svg').read_text()
    assert '>B<' not in (tmp_path/'default.svg').read_text()
    assert '>Hidden B<' in (tmp_path/'explicit.svg').read_text()
    with pytest.raises(ValueError,match='unknown categorical'):mapping(['C'])


def test_full_color_copy_isolation_na_and_mapping_clone():
    colors={'A':'red','B':'blue'}
    mapping=ts.ColorMapping(levels=['A'],colors=['red'],full_col=colors,na_col='green')
    colors['B']='yellow'
    clone=ts.ColorMapping(col_fun=mapping)
    np.testing.assert_array_equal(clone(['B'],bytes=True),[[0,0,255]])
    np.testing.assert_array_equal(mapping([None],bytes=True),[[0,128,0]])
    isolated=copy.deepcopy(mapping)
    np.testing.assert_array_equal(isolated(['B'],bytes=True),mapping(['B'],bytes=True))


def test_full_color_mapping_rejects_nonmapping_incomplete_and_continuous_controls():
    with pytest.raises((TypeError,ValueError),match='full_col'):
        ts.ColorMapping(levels=['A'],colors=['red'],full_col=['red','blue'])
    with pytest.raises(ValueError,match='full_col'):
        ts.ColorMapping(levels=['A'],colors=['red'],full_col={'B':'blue'})
    with pytest.raises(ValueError,match='categorical'):
        ts.ColorMapping([0,1],['red','blue'],full_col={'A':'red'})
