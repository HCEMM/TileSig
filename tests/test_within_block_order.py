import numpy as np
import pytest
from scipy.sparse import csr_matrix


def _order(values, axis, order, breaks, mode, *, budget=None, seed=17, **hierarchy):
    from tilesig.within_block_order import WithinOrderPolicy, order_within_blocks

    size = values.shape[0 if axis == 'row' else 1]
    return order_within_blocks(
        values, axis, order, breaks, WithinOrderPolicy(mode, **hierarchy),
        source_ids=[f'item-{i}' for i in range(size)], random_state=seed, max_bytes=budget,
    )


def test_input_restores_source_positions_within_each_fixed_display_block():
    values = np.arange(18).reshape(6, 3)
    supplied_order = np.array([5, 1, 4, 2, 0, 3])
    breaks = np.array([3, 5])

    result = _order(values, 'row', supplied_order, breaks, 'input')

    assert result.order.tolist() == [1, 4, 5, 0, 2, 3]
    assert supplied_order.tolist() == [5, 1, 4, 2, 0, 3]
    assert breaks.tolist() == [3, 5]
    assert result.children is None


@pytest.mark.parametrize('axis', ['row', 'col'])
def test_local_svd_uses_all_opposite_axis_features_for_each_block(axis):
    shape = np.array([[0, 0, 4, 1], [0, 0, -3, 1], [0, 0, 0, 2], [0, 0, 1, -5]], dtype=np.float32)
    # The large block would dominate the top two directions of a shared SVD.
    source = np.vstack([shape, 1e5 * shape[:, ::-1]])
    values = source if axis == 'row' else source.T
    original = values.copy()

    result = _order(values, axis, [7, 5, 4, 6, 3, 0, 1, 2], [4], 'svd')

    assert result.order.tolist() == [4, 6, 5, 7, 0, 2, 1, 3]
    np.testing.assert_array_equal(values, original)
    assert result.children is None


def test_repeated_seed_and_block_order_leave_the_same_local_svd_result():
    values = np.random.default_rng(55).normal(size=(40, 18)).astype(np.float32)
    small = list(reversed(range(0, 16)))
    large = list(reversed(range(16, 40)))

    first = _order(values, 'row', small + large, [16], 'svd')
    repeated = _order(values, 'row', small + large, [16], 'svd')
    swapped = _order(values, 'row', large + small, [24], 'svd')

    assert first.order.tolist() == repeated.order.tolist()
    assert first.order[:16].tolist() == swapped.order[24:].tolist()
    assert first.order[16:].tolist() == swapped.order[:24].tolist()


def test_svd_falls_back_to_source_order_for_constant_rank_one_and_singleton():
    values = np.array([[2, 2], [2, 2], [2, 2], [1, 3], [-1, -3], [2, 6], [1, 5]], dtype=np.float32)

    result = _order(values, 'row', [2, 0, 1, 6, 5, 3, 4], [3, 4], 'svd')

    assert result.order.tolist() == [0, 1, 2, 6, 3, 4, 5]


def test_svd_keeps_source_identity_order_for_equal_profiles():
    values = np.array([[4, 1], [-3, 1], [0, 2], [1, -5], [4, 1], [0, 0]], dtype=np.float32)

    result = _order(values, 'row', [4, 3, 2, 1, 0, 5], [5], 'svd')

    assert result.order.tolist() == [3, 1, 2, 0, 4, 5]


def test_sparse_and_dense_profiles_have_the_same_column_order():
    values = np.array([[4, -3, 0, 1, 0], [1, 1, 2, -5, 0], [0, 0, 0, 0, 1]], dtype=np.float32)

    result = _order(csr_matrix(values), 'col', [3, 1, 2, 0, 4], [4], 'svd')

    assert result.order.tolist() == [0, 2, 1, 3, 4]


def test_hierarchical_order_keeps_identity_bound_child_trees_and_uses_configured_distance():
    values = np.array([[0, 0], [3, 4], [2, 1], [9, 3]], dtype=np.float32)

    result = _order(values, 'row', [2, 1, 0, 3], [3], 'hierarchical', method='complete', metric='manhattan')

    assert result.order.tolist() == [1, 0, 2, 3]
    left, right = result.children
    assert left.labels == ('item-0', 'item-1', 'item-2')
    assert left.leaf_labels == ('item-1', 'item-0', 'item-2')
    assert left.linkage[:, 2].tolist() == [3, 7]
    assert right.leaf_labels == ('item-3',)
    assert right.linkage.shape == (0, 4)


def test_two_items_can_be_reordered_by_svd_when_rank_is_two():
    values = np.array([[4, 0], [0, 2], [7, 7]], dtype=np.float32)

    result = _order(values, 'row', [0, 1, 2], [2], 'svd')

    assert result.order.tolist() == [1, 0, 2]


def test_unsplit_axis_returns_selected_global_order_without_local_sorting():
    values = np.array([[4, 0], [0, 3], [-1, 0], [0, -2]], dtype=np.float32)

    result = _order(values, 'row', [3, 2, 0, 1], [], 'svd', budget=1)

    assert result.order.tolist() == [3, 2, 0, 1]
    assert not result.report['applied']


@pytest.mark.parametrize('mode', ['svd', 'hierarchical'])
def test_profile_gather_and_ordering_workspace_are_preflighted(mode):
    values = np.broadcast_to(np.float32(2), (8, 4096))

    with pytest.raises(ValueError, match='max_clustering_bytes'):
        _order(values, 'row', [0, 2, 4, 6, 1, 3, 5, 7], [4], mode, budget=4096)


def test_hierarchy_rejects_a_nonhierarchical_method_for_singleton_blocks():
    values = np.ones((2, 2), dtype=np.float32)

    with pytest.raises(ValueError, match='hierarchical linkage method'):
        _order(values, 'row', [0, 1], [1], 'hierarchical', method='kmeans')
