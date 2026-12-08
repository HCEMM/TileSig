"""Context-local visual defaults; numerical defaults cannot change implicitly."""
from contextvars import ContextVar
import copy

_options=ContextVar('tilesig_visual_options',default={})
_allowed={'style','dpi','width_mm','font_family','heatmap_name','row_title','column_title',
          'height_mm','row_gap_mm','column_gap_mm','rect_gp','body_border','body_border_gp',
          'row_title_side','column_title_side','row_title_rot','column_title_rot','row_title_gp','column_title_gp',
          'row_names_gp','column_names_gp','row_names_max_width_mm','column_names_max_height_mm','row_names_centered','column_names_centered',
          'na_col','row_names_side','column_names_side','row_dend_side','column_dend_side','row_names_rot','column_names_rot',
          'label_policy','row_dend_width_mm','column_dend_height_mm','row_dend_gp','column_dend_gp','row_dend_node_gp','column_dend_node_gp','show_heatmap_legend',
          'heatmap_legend_side','annotation_legend_side','heatmap_legend_param','annotation_legend_param','legend_max_width_mm','legend_max_height_mm',
          'output_width','autoscale','autoscale_max_width','aspect_ratio','col_split_gap',
          'row_split_gap','row_dendro','col_dendro','dendro_power','split_dendrogram',
          'row_dendrogram','column_dendrogram','auto_dendrogram_max_items','show_rownames','show_colnames',
          'show_cluster_labels','cluster_label_fontsize','cmap','z_score_size','rasterized',
          'png_compression','heatmap_element_border','heatmap_element_border_color',
          'heatmap_element_border_width','cluster_border_width','row_fontsize','col_fontsize',
          'legend_fontsize','scoring_fontsize','max_canvas_pixels','max_canvas_dimension','discrete_palette'}


def ht_opt(name=None,*,RESET=False,**settings):
    """Get/set visual defaults in the current context; RESET restores defaults.

    Python keys use HeatmapConfig's names/units. This never changes z-score,
    clustering, filtering, numerical compression or color-domain defaults.
    """
    if RESET:_options.set({})
    unknown=set(settings)-_allowed
    if unknown:raise ValueError('not a visual global option: '+', '.join(sorted(unknown)))
    if settings:_options.set({**_options.get(),**copy.deepcopy(settings)})
    result=copy.deepcopy(_options.get())
    return result.get(name) if name is not None else result


def resolve_options(explicit):
    result=ht_opt()
    for key,value in explicit.items():
        if value is not None or key not in result:result[key]=value
    return result


ht_global_opt=ht_opt
__all__=['ht_opt','ht_global_opt']
