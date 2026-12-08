"""Regression coverage for public API contracts found during the release audit."""

import numpy as np
import pandas as pd
import pytest
from scipy import sparse
from scipy.cluster.hierarchy import linkage

import tilesig as ts


@pytest.fixture
def matrix():
    return pd.DataFrame(
        [[1.0, 4.0, 7.0], [3.0, 5.0, 8.0], [8.0, 2.0, 5.0]],
        index=["r1", "r2", "r3"],
        columns=["c1", "c2", "c3"],
    )


@pytest.mark.parametrize("constructor", [sparse.coo_matrix, sparse.dia_matrix, sparse.bsr_matrix])
def test_nonindexable_sparse_sources_read_bounded_cartesian_blocks(matrix, constructor):
    original = constructor(matrix)
    source = ts.as_matrix_source(original, block_bytes=128)
    view = source.subset([2, 0], [2, 1])
    first = view.read()
    np.testing.assert_array_equal(first, [[5.0, 2.0], [7.0, 4.0]])
    first[0, 0] = -10.0
    np.testing.assert_array_equal(view.read(), [[5.0, 2.0], [7.0, 4.0]])
    np.testing.assert_array_equal(original.toarray(), matrix.to_numpy())


@pytest.mark.parametrize(
    "options, pair",
    [
        ({"col": "garnet", "cmap": "viridis"}, "col and cmap"),
        ({"name": "A", "heatmap_name": "B"}, "name and heatmap_name"),
        ({"width": 42, "width_mm": 66}, "width and width_mm"),
        ({"width_mm": 66, "width": 42}, "width and width_mm"),
    ],
)
def test_prepared_view_rejects_conflicting_aliases(matrix, options, pair):
    prepared = ts.prepare_heatmap(matrix, ordering=None, z_score=False)
    with pytest.raises(TypeError, match=pair):
        prepared.heatmap(**options)


@pytest.mark.parametrize(
    "options, pair",
    [
        ({"col": "garnet", "cmap": "viridis"}, "col and cmap"),
        ({"name": "A", "heatmap_name": "B"}, "name and heatmap_name"),
        ({"row_split": ["A", "A", "B"], "row_cluster_map": ["C", "C", "D"]},
         "row_split and row_cluster_map"),
        ({"column_split": ["A", "A", "B"], "col_cluster_map": ["C", "C", "D"]},
         "col_split and col_cluster_map"),
    ],
)
def test_heatmap_rejects_conflicting_alias_and_split_options(matrix, options, pair):
    with pytest.raises(TypeError, match=pair):
        ts.Heatmap(matrix, **options)


def test_explicit_linkage_cannot_be_silently_replaced_by_cluster_rows(matrix):
    supplied = linkage([[0.0], [1.0], [20.0]], method="single")
    competing = linkage([[20.0], [1.0], [0.0]], method="single")
    with pytest.raises(TypeError, match="cluster_rows and row_linkage_input"):
        ts.Heatmap(matrix, cluster_rows=supplied, row_linkage_input=competing)


def test_matrix_keyword_names_are_reported_on_duplicate_input(matrix):
    with pytest.raises(TypeError, match="matrix and df"):
        ts.Heatmap(matrix, df=matrix)


def test_within_block_input_leaves_explicit_split_permutation_intact(matrix):
    plot = ts.Heatmap(
        matrix, row_order=["r2", "r1", "r3"], row_split=["A", "A", "B"],
        row_within_block_order="input", z_score=False,
    )
    np.testing.assert_array_equal(ts.row_order(plot), [1, 0, 2])


def test_unbound_angular_order_reports_actual_method(matrix):
    result = ts.algorithm_result(ts.Heatmap(matrix, z_score=False), "row")
    assert result.method == "svd_angular"
    assert result.report["backend"] == "numpy.linalg.svd"
    assert result.ordered_ids == ("r3", "r1", "r2")


def test_unbound_explicit_order_reports_only_the_selected_axis_method(matrix):
    plot = ts.Heatmap(matrix, row_order=["r3", "r2", "r1"], z_score=False)
    rows, columns = ts.algorithm_result(plot, "row"), ts.algorithm_result(plot, "col")
    assert rows.method == "explicit_order"
    assert rows.report["backend"] == "caller"
    assert columns.method == "svd_angular"
    assert rows.ordered_ids == ("r3", "r2", "r1")


def test_supplied_tree_provenance_excludes_skipped_angular_order(matrix):
    tree = linkage([[0.0], [1.0], [20.0]], method="single")
    plot = ts.Heatmap(matrix, cluster_rows=tree, z_score=False)
    rows = ts.algorithm_result(plot, "row")
    assert rows.method == "supplied_linkage"
    assert rows.report["backend"] == "supplied_linkage"
    np.testing.assert_array_equal(rows.linkage, tree)


def test_unbound_source_result_orders_retained_input_axis_ids(matrix):
    plot = ts.SourceHeatmap(
        ts.as_matrix_source(matrix), row_order=[2, 0, 1], column_order=[2, 0, 1],
        row_cluster=False, col_cluster=False, reverse_columns=True, z_score=False,
    )
    rows, columns = ts.algorithm_result(plot, "row"), ts.algorithm_result(plot, "col")
    assert rows.item_ids == ("r1", "r2", "r3")
    np.testing.assert_array_equal(rows.order, [2, 0, 1])
    assert rows.method == "explicit_order"
    assert columns.item_ids == ("c1", "c2", "c3")
    np.testing.assert_array_equal(columns.order, [1, 0, 2])
    assert columns.report["display_order_steps"][-1]["method"] == "reverse_columns"


def test_algorithm_input_owns_finite_nullable_numeric_dataframe():
    data = pd.DataFrame({"a": pd.array([1, 2], dtype="Int64")}, index=["r1", "r2"])
    result = ts.AlgorithmInput(data)
    data.iloc[0, 0] = 100
    assert result.item_ids == ("r1", "r2")
    np.testing.assert_array_equal(result.data, [[1], [2]])


def test_legacy_save_handles_case_and_a_pathlike_destination(matrix, tmp_path):
    plot = ts.ClusterMapPlotter(matrix, style="legacy", row_cluster=False, col_cluster=False, dpi=72)
    target = tmp_path / "test.png"
    plot.save(target, fmt="PNG")
    assert target.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_legacy_save_rejects_an_unknown_suffix_without_alternate_output(matrix, tmp_path):
    plot = ts.ClusterMapPlotter(matrix, style="legacy", row_cluster=False, col_cluster=False, dpi=72)
    with pytest.raises(ValueError, match="Unsupported format"):
        plot.save(str(tmp_path / "test.unknown"))
    assert not list(tmp_path.iterdir())


def test_explicit_item_order_validates_split_groups_after_the_permutation(matrix):
    labels = pd.Series(["A", "B", "A"], index=matrix.index)
    grouped = ts.Heatmap(matrix, row_split=labels, row_order=["r2", "r3", "r1"], z_score=False)
    np.testing.assert_array_equal(ts.row_order(grouped), [1, 2, 0])
    interleaved = ts.Heatmap(matrix, row_split=labels, row_order=["r1", "r2", "r3"], z_score=False)
    with pytest.raises(ValueError, match="noncontiguous split groups"):
        ts.row_order(interleaved)


def test_prepared_view_can_reset_a_palette_and_name_with_none(matrix):
    prepared = ts.prepare_heatmap(matrix, col="viridis", name="Caller label", ordering=None)
    cleared = prepared.heatmap(col=None, name=None)
    assert cleared.cmap == "garnet"
    assert cleared.heatmap_name == "matrix"


def test_source_algorithm_result_ids_follow_original_filtered_axes():
    data = pd.DataFrame(
        [[1.0, np.nan, 7.0], [3.0, np.nan, 9.0], [8.0, np.nan, 5.0], [7.0, np.nan, 2.0]],
        index=["r1", "r2", "r3", "r4"], columns=["c1", "c2", "c3"],
    )
    plot = ts.SourceHeatmap(
        ts.as_matrix_source(data), row_order=[3, 2, 0, 1], column_order=[2, 0, 1],
        df_filter=["r4", "r1"], row_cluster=False, col_cluster=False, reverse_columns=True,
        z_score=False,
    )
    rows, columns = ts.algorithm_result(plot, "row"), ts.algorithm_result(plot, "col")
    assert rows.item_ids == ("r1", "r4") and rows.ordered_ids == ("r4", "r1")
    assert columns.item_ids == ("c1", "c3") and columns.ordered_ids == ("c1", "c3")
    assert rows.report["device"] == "cpu"
