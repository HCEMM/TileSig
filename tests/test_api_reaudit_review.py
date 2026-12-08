"""Scientific identity and palette regressions from the independent API review."""

import numpy as np
import pandas as pd
from PIL import Image
import pytest

import tilesig as ts


def separated_matrix():
    return pd.DataFrame(
        [[1.0, 3.0, 2.0], [2.0, 4.0, 3.0],
         [91.0, 89.0, 94.0], [93.0, 95.0, 99.0]],
        index=list("abcd"), columns=list("xyz"),
    )


@pytest.mark.parametrize("axis", ["row", "col"])
def test_aggregate_block_sort_cannot_override_explicit_item_order(axis):
    data = separated_matrix()
    if axis == "col":
        data = data.T
    prefix = "row" if axis == "row" else "column"
    options = {prefix + "_order": list("dcba"), prefix + "_split": list("AABB"),
               axis + "_cluster_order": "avg_asc"}
    plot = ts.Heatmap(data, z_score=False, **options)
    result = ts.algorithm_result(plot, axis)
    assert result.ordered_ids == tuple("dcba")
    assert result.method == "explicit_order"


@pytest.mark.parametrize("axis", ["row", "col"])
def test_km_provenance_records_the_actual_fit_and_repeat_policy(axis):
    data = separated_matrix() if axis == "row" else separated_matrix().T
    prefix = "row" if axis == "row" else "column"
    plot = ts.Heatmap(data, z_score=False, random_state=17,
                      **{prefix + "_km": 2, prefix + "_km_repeats": 2})
    result = ts.algorithm_result(plot, axis)
    assert result.report["backend"] == "sklearn.MiniBatchKMeans"
    assert result.report["resolved_method"] == "kmeans"
    assert result.report["n_clusters"] == 2 and result.report["repeats"] == 2
    assert result.report["consensus"] == "aligned_label_vote"
    assert result.labels.nunique() == 2


@pytest.mark.parametrize("numeric", [False, True])
@pytest.mark.parametrize("mapping_object", [False, True])
def test_canonical_cmap_and_col_produce_the_same_categorical_pixels(
    numeric, mapping_object, tmp_path,
):
    states = [10, 20] if numeric else ["x", "y"]
    data = pd.DataFrame([states], index=["item"], columns=["left", "right"])
    palette = dict(zip(states, ["red", "blue"]))
    if mapping_object:
        palette = ts.ColorMapping(colors=palette)
    options = dict(width=30, height=15, dpi=72, row_dendrogram="none",
                   column_dendrogram="none", show_heatmap_legend=False)
    reference = ts.Heatmap(data, col=palette, **options)
    canonical = ts.Heatmap(data, cmap=palette, **options)
    assert not canonical.z_score
    left, right = tmp_path / "col.png", tmp_path / "cmap.png"
    reference.save(left)
    canonical.save(right)
    with Image.open(left) as a, Image.open(right) as b:
        np.testing.assert_array_equal(np.asarray(a.convert("RGB")), np.asarray(b.convert("RGB")))


@pytest.mark.parametrize("palette", [
    {"x": "red", "y": "blue"},
    ts.ColorMapping(colors={"x": "red", "y": "blue"}),
    ts.colorRamp2([0, 1], ["red", "blue"]),
])
def test_cmap_rejects_a_second_color_space_like_col(palette):
    with pytest.raises(ValueError, match="color_space requires a continuous palette"):
        ts.Heatmap(pd.DataFrame([[0, 1]]), cmap=palette, color_space="RGB")


@pytest.mark.parametrize("origin", ["config", "global"])
def test_categorical_palette_from_config_or_visual_context_is_honored(origin):
    data = pd.DataFrame([[10, 20]])
    palette = {10: "red", 20: "blue"}
    previous = ts.ht_opt()
    try:
        if origin == "config":
            plot = ts.Heatmap(data, config=ts.HeatmapConfig(cmap=palette))
        else:
            ts.ht_opt(cmap=palette)
            plot = ts.Heatmap(data)
        assert not plot.z_score
        assert plot._category_colors == {0: "#BEBEBE", 1: "red", 2: "blue"}
    finally:
        ts.ht_opt(RESET=True, **previous)


@pytest.mark.parametrize("axis", ["row", "col"])
@pytest.mark.parametrize("as_series", [False, True])
def test_numeric_keyed_cluster_maps_preserve_source_membership(axis, as_series):
    data = separated_matrix()
    data.index = [10, 20, 30, 40]
    if axis == "col":
        data = data.T
    groups = {10: "A", 20: "B", 30: "A", 40: "B"}
    mapping = pd.Series(groups) if as_series else groups
    plot = ts.Heatmap(data, z_score=False, random_state=17,
                      **{axis + "_split": 2, axis + "_cluster_map": mapping})
    result = ts.algorithm_result(plot, axis)
    assert result.labels.to_dict() == {str(k): v for k, v in groups.items()}


def test_cluster_map_rejects_identifiers_that_collide_after_string_conversion():
    data = separated_matrix()
    data.index = [10, 20, 30, 40]
    plot = ts.Heatmap(data, row_split=2,
                      row_cluster_map={10: "A", "10": "B", 20: "A", 30: "B", 40: "B"})
    with pytest.raises(ValueError, match="cluster-map source identifiers must be unique"):
        ts.row_order(plot)


@pytest.mark.parametrize("axis", ["row", "col"])
def test_source_identity_order_is_an_explicit_binding_constraint(axis):
    data = separated_matrix() if axis == "row" else separated_matrix().T
    prefix = "row" if axis == "row" else "column"
    plot = ts.SourceHeatmap(ts.as_matrix_source(data),
                            **{prefix + "_order": np.arange(4)})
    external = ts.AlgorithmResult.from_order([3, 2, 1, 0], list("abcd"))
    with pytest.raises(ValueError, match="conflicts with an explicit order"):
        ts.bind_algorithm(plot, axis, external)
