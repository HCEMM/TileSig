from .renderer import ClusterMapPlotter
from .annotation import SimpleAnnotation, ColorAnnotation, ExpressionAnnotation, BoxplotAnnotation
from .h5ad import H5Data, read_h5ad
from .config import HeatmapConfig
from .style import Appearance, ColorMapping, colorRamp2
from .palettes import heatmap_palettes
from .api import *
from .api import __all__ as _api_exports
from .annotations_extra import *
from .annotations_extra import __all__ as _annotation_exports
from .sets import *
from .sets import __all__ as _set_exports
from .helpers import *
from .helpers import __all__ as _helper_exports
from .specialized import *
from .specialized import __all__ as _specialized_exports
from .barplot import StackedBarAnnotation
from .options import ht_opt, ht_global_opt
from .decorations import *
from .decorations import __all__ as _decoration_exports

__all__ = [
	'ClusterMapPlotter',
	'SimpleAnnotation', 'ColorAnnotation',
	'ExpressionAnnotation',
	'BoxplotAnnotation',
	'HeatmapConfig',
	'H5Data',
	'read_h5ad',
	'Appearance', 'ColorMapping', 'colorRamp2', 'heatmap_palettes',
	'StackedBarAnnotation',
	'ht_opt', 'ht_global_opt',
]
__all__ = list(dict.fromkeys(__all__ + _api_exports + _annotation_exports + _set_exports + _helper_exports + _specialized_exports + _decoration_exports))

from .axes import *
from .axes import __all__ as _axis_exports
__all__ = list(dict.fromkeys(__all__ + _axis_exports))

from .graphics import subset_gp
__all__.append("subset_gp")

from .text_layout import smartAlign2
__all__.append("smartAlign2")

from .text_boxes import *
from .text_boxes import __all__ as _text_exports
__all__=list(dict.fromkeys(__all__+_text_exports))

from .grouped_textboxes import GroupedTextboxAnnotation
__all__.append('GroupedTextboxAnnotation')

from .interval_sets import make_interval_comb_mat
__all__.append('make_interval_comb_mat')

from .upset_annotations import *
from .upset_annotations import __all__ as _upset_annotation_exports
__all__=list(dict.fromkeys(__all__+_upset_annotation_exports))

from .legends import *
from .legends import __all__ as _legend_exports
__all__=list(dict.fromkeys(__all__+_legend_exports))

from .annotation_ops import *
from .annotation_ops import __all__ as _annotation_op_exports
__all__=list(dict.fromkeys(__all__+_annotation_op_exports))

from .dendrograms import *
from .dendrograms import __all__ as _dendrogram_exports
__all__=list(dict.fromkeys(__all__+_dendrogram_exports))

from .object_ops import *
from .object_ops import __all__ as _object_op_exports
__all__=list(dict.fromkeys(__all__+_object_op_exports))

from .genomic import convert_intervals
__all__.append("convert_intervals")

from .matrix_source import MatrixSource, as_matrix_source
__all__ += ["MatrixSource", "as_matrix_source"]

from .source_render import SourceHeatmap
__all__.append("SourceHeatmap")

from .compatibility import pheatmap
__all__.append('pheatmap')

from .single_cell import GroupSummary, CellClusteringResult, aggregate_groups, cluster_cells
__all__ += ['GroupSummary', 'CellClusteringResult', 'aggregate_groups', 'cluster_cells']

from .dot_heatmap import DotHeatmap
__all__.append('DotHeatmap')

from ._version import __version__
__all__.append("__version__")

from .slice_drawing import HeatmapSliceContext
__all__.append('HeatmapSliceContext')

from .comparison import HeatmapComparison, compare_heatmap, compare_heatmap2, compare_pheatmap
# Dotted R spelling is available through getattr; Python code uses heatmap2.
globals()['compare_heatmap.2']=compare_heatmap2
__all__ += ['HeatmapComparison','compare_heatmap','compare_heatmap2','compare_pheatmap']

from .algorithm_types import AlgorithmInput, AlgorithmResult
from .algorithms import AlgorithmRegistry, run_algorithm
__all__ += ['AlgorithmInput', 'AlgorithmResult', 'AlgorithmRegistry', 'run_algorithm']

from .algorithm_binding import bind_algorithm, algorithm_result
__all__ += ['bind_algorithm', 'algorithm_result']

from .reproducibility import export_bundle, verify_bundle
__all__ += ['export_bundle', 'verify_bundle']

from .prepared import PreparedHeatmap, prepare_heatmap
from .preparation_cache import PreparationCache
__all__ += ['PreparedHeatmap', 'prepare_heatmap', 'PreparationCache']

from .signal_heatmap import SignalHeatmapData, prepare_signal_heatmap, SignalHeatmap
__all__ += ['SignalHeatmapData', 'prepare_signal_heatmap', 'SignalHeatmap']

from .block_summary import BlockSummary, prepare_block_summary
from .block_heatmap import block_heatmap
__all__ += ['BlockSummary', 'prepare_block_summary', 'block_heatmap']
