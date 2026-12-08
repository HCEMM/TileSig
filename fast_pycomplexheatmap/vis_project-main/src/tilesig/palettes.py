"""Named continuous and categorical colors; no numeric transformation."""
import colorsys
import copy
import numpy as np


_DEFAULT_HEATMAP_PALETTE = 'garnet'
_HEATMAP_PALETTES = {
    'verdigris': ('#174F59', '#78AFB2', '#F5F2EA', '#D59B76', '#9F4524'),
    'moorland': ('#623870', '#AB87B7', '#F4F1E8', '#B5BA78', '#566426'),
    'sundial': ('#3D4285', '#8F96CC', '#F5F2ED', '#DDB269', '#976010'),
    'fjord': ('#394150', '#959DAA', '#F2F2EE', '#77C0B7', '#00776E'),
    'cyclamen': ('#1C5846', '#82B39E', '#F4F1ED', '#CB91B4', '#862E64'),
    'highland': ('#576541', '#A6B394', '#F2F1E7', '#8BA9DA', '#28549C'),
    'anemone': ('#512D65', '#9C80B4', '#F7F0ED', '#E9A095', '#AE4A51'),
    'abalone': ('#116775', '#7DC0C2', '#F1F3EF', '#B59BCD', '#674382'),
    'shale': ('#795848', '#BA9B88', '#F3F1EA', '#9AABBC', '#3E5770'),
    'afterglow': ('#9BE8D8', '#427E76', '#252830', '#955D60', '#FFBA91'),
    'sirocco': ('#194B69', '#799FB3', '#ECD394', '#C5785C', '#8C3450'),
    'orchard': ('#54305D', '#986B9E', '#E7B098', '#7F9F83', '#286443'),
    'wisteria': ('#29496A', '#748BB7', '#CEBDE6', '#C2886A', '#8B4B22'),
    'juniper': ('#65304D', '#A16F8E', '#BDCCA2', '#7295AE', '#2B4F74'),
    'cameo': ('#743D31', '#B17963', '#E4AFC8', '#8188BC', '#363F7F'),
    'horizon': ('#3D4551', '#738797', '#ADD0E7', '#AC8054', '#735036'),
    'celadon': ('#0D4965', '#608DA5', '#9AD0B8', '#B2809F', '#722F60'),
    'nocturne': ('#F3CE79', '#9A7541', '#202C48', '#497CA5', '#9FE5ED'),
    'amethyst': ('#A2DEE2', '#44747B', '#361F45', '#A35978', '#F9B9C6'),
    'briar': ('#C9BBF3', '#746EAC', '#2B4029', '#A5794A', '#F7D7A8'),
    'garnet': ('#31336D', '#62829E', '#F1F1F1', '#79141F', '#D60A0D'),
    'kingfisher': ('#29317F', '#334EBF', '#6EA2E0', '#B78B75', '#FFAD00'),
}


def heatmap_palettes() -> dict[str, tuple[str, ...]]:
    """Return the built-in numeric heatmap palettes and their five hex colors.

    Colors run from the low to the high end of the display range. Pass a
    name to ``Heatmap(..., col=name)`` and append ``_r`` to reverse its scale.
    The result is a copy, so changes to it do not affect TileSig defaults.
    """
    return _HEATMAP_PALETTES.copy()


def _continuous_palette_colors(palette, *, native):
    if native and (palette is None or isinstance(palette, str) and palette == 'auto'):
        palette = _DEFAULT_HEATMAP_PALETTE
    if not isinstance(palette, str):
        return None
    if native and palette == 'complexheatmap':
        return ('blue', '#EEEEEE', 'red')
    name = palette.removesuffix('_r')
    colors = _HEATMAP_PALETTES.get(name)
    return colors[::-1] if colors is not None and name != palette else colors


def resolve_palette(palette=None):
    """Freeze the context's visual choice when an object is constructed."""
    if palette is None or (isinstance(palette,str) and palette=='auto'):
        from .options import ht_opt
        palette=ht_opt('discrete_palette')
        if palette is None:palette='Set1'
    return copy.deepcopy(palette)


def _native_colors():
    i=0
    while True:
        hue=(i*.618033988749895)%1.
        rgb=colorsys.hsv_to_rgb(hue,min(.65+(i%3)*.1,1.),min(.85+(i%2)*.05,1.))
        yield tuple(int(c*255) for c in rgb)
        i+=1


def discrete_colors(n,palette=None):
    """RGB bytes: named qualitative prefix, native extension, explicit override.

    Finite named palettes retain their standard order. Extra categories use
    the existing native hue generator rather than silently repeating colors.
    A caller-provided color list must cover every requested category.
    """
    from matplotlib.colors import to_rgb
    if isinstance(n,(bool,np.bool_)) or not isinstance(n,(int,np.integer)) or n<0:raise ValueError('color count must be a nonnegative integer')
    if not n:return []
    palette=resolve_palette(palette)
    if isinstance(palette,str):
        if palette=='legacy':
            native=_native_colors();return [next(native) for _ in range(n)]
        from matplotlib import colormaps
        cmap=colormaps.get_cmap(palette)
        if hasattr(cmap,'colors') and cmap.N<=20:base=list(cmap.colors)
        else:base=cmap(np.linspace(0,1,n))[:,:3]
        result=[tuple(np.rint(np.asarray(to_rgb(c))*255).astype(int)) for c in base[:n]]
        seen=set(result);native=_native_colors()
        while len(result)<n:
            c=next(native)
            if c not in seen:result.append(c);seen.add(c)
        return result
    try:base=list(palette)
    except TypeError as exc:raise TypeError('discrete palette must be a palette name or color list') from exc
    if len(base)<n:raise ValueError('explicit discrete palette needs one color per category')
    return [tuple(np.rint(np.asarray(to_rgb(c))*255).astype(int)) for c in base[:n]]
