import numpy as np
import pandas as pd
import pytest
import tilesig as ts


def matrix():return pd.DataFrame([[0.,1.],[2.,3.]],index=['a','b'],columns=['X','Y'])


def test_explicit_color_space_changes_lut_without_values_or_default_changes():
    plain=ts.Heatmap(matrix(),col=['blue','red'],z_score=False)
    lab=ts.Heatmap(matrix(),col=['blue','red'],color_space='LAB',z_score=False)
    srgb=ts.Heatmap(matrix(),col=['blue','red'],color_space='sRGB',z_score=False)
    for h in [plain,lab,srgb]:h._compute_clustering()
    assert not np.array_equal(lab._generate_lut(),srgb._generate_lut())
    np.testing.assert_array_equal(plain._matrix_sorted,lab._matrix_sorted)
    np.testing.assert_allclose(plain._generate_lut()[128],srgb._generate_lut()[128],atol=2)
    with pytest.raises(ValueError,match='color_space'):ts.Heatmap(matrix(),color_space='invalid')


def test_post_fun_draws_after_labels_and_keeps_existing_cell_callback(tmp_path):
    calls=[]
    def post(owner,sink,layout):
        calls.append(owner._matrix_sorted.shape)
        sink.write('<text x="20" y="20" font-size="12">POST</text>')
    h=ts.Heatmap(matrix(),post_fun=post,cell_fun=lambda *args:calls.append('cell'),z_score=False,dpi=96)
    for ext in ['svg','png','pdf']:h.save(tmp_path/f'post.{ext}')
    assert calls==(['cell']*4+[(2,2)])*3
    svg=(tmp_path/'post.svg').read_text()
    assert svg.rfind('>POST<')>svg.rfind('>matrix<')
    with pytest.raises(TypeError,match='post_fun'):ts.Heatmap(matrix(),post_fun=True)
