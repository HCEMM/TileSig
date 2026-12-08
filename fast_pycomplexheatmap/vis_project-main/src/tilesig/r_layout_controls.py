"""Opt-in absolute component constraints over the existing measured geometry."""
import numbers
import numpy as np


def extract(plotter, kwargs):
    constraints = {}
    config = kwargs.get('config')
    for axis in ('width', 'height'):
        key = 'heatmap_' + axis
        value = kwargs.pop(key, None)
        if value is None:
            continue
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real) or not np.isfinite(value) or value <= 0:
            raise ValueError(key + ' must be positive finite absolute millimetres')
        body_keys = [axis + '_mm'] + (['output_width'] if axis == 'width' else [])
        if any(kwargs.get(k) is not None or getattr(config, k, None) is not None for k in body_keys):
            raise TypeError(key + ' conflicts with an explicit body ' + axis)
        if kwargs.get('autoscale', getattr(config, 'autoscale', False)):
            raise ValueError(key + ' conflicts with autoscale')
        constraints[axis] = float(value)
    if constraints and kwargs.get('style', getattr(config, 'style', 'complexheatmap')) != 'complexheatmap':
        raise ValueError('total heatmap dimensions require native complexheatmap style')
    plotter._r_component_constraints = constraints


def validate_resolved(p):
    if not getattr(p,'_r_component_constraints',None):
        return
    if p.style!='complexheatmap':
        raise ValueError('total heatmap dimensions require native complexheatmap style')
    if p.autoscale:
        raise ValueError('total heatmap dimensions conflict with resolved autoscale')
    for axis in p._r_component_constraints:
        keys=[axis+'_mm']+(['output_width'] if axis=='width' else [])
        if any(p._visual_options.get(key) is not None for key in keys):
            raise ValueError('heatmap_'+axis+' conflicts with resolved body '+axis)


def constrained_layout(p, native):
    """Solve body size without scaling names/bands or external legend geometry.

    The component envelope includes body, names, titles, trees and annotation
    geometry, but excludes outer canvas padding and independently packed legends.
    """
    constraints = getattr(p, '_r_component_constraints', {})
    if not constraints or getattr(p, '_r_layout_trial', False):
        return native(p)
    opt = p._visual_options
    original = getattr(p, '_shared_body', None)
    original_dpi = p.dpi
    locked = getattr(p, '_r_shared_axis', None)
    width = opt.get('output_width')
    width = p._appearance.mm(p._appearance.body_width_mm) if width is None else float(width)
    height = p._appearance.mm(opt['height_mm']) if opt.get('height_mm') is not None else width * (p.aspect_ratio or .75)
    body = list(original or (width, height))
    target = {axis: p._appearance.mm(value) for axis, value in constraints.items()}
    for axis, index in [('width', 0), ('height', 1)]:
        if axis in target and axis != locked:
            body[index] = target[axis]
    if 'width' in target and 'height' not in target and original is None and opt.get('height_mm') is None:
        body[1] = body[0] * (p.aspect_ratio or .75)
    p._r_layout_trial = True
    try:
        for iteration in range(32):
            p._shared_body = tuple(body)
            layout = native(p)
            _, _, actual_width, actual_height = layout['heatmap_component_box']
            errors = {axis: (actual_width if axis == 'width' else actual_height) - wanted
                      for axis, wanted in target.items()}
            if all(abs(error) < .04 for error in errors.values()):
                break
            for axis, index in [('width', 0), ('height', 1)]:
                if axis not in errors:
                    continue
                if axis == locked and abs(errors[axis]) >= .04:
                    raise ValueError('heatmap_' + axis + ' cannot fit the composition shared body axis')
                body[index] -= errors[axis]
                if body[index] <= 0:
                    raise ValueError('heatmap_' + axis + ' is too small to fit measured names/annotations/titles')
            if 'width' in target and 'height' not in target and original is None and opt.get('height_mm') is None:
                body[1] = body[0] * (p.aspect_ratio or .75)
        else:
            raise ValueError('total heatmap dimensions cannot fit the requested measured component')
        p._r_layout_trial = False
        return native(p)  # enforce the existing final canvas budgets
    finally:
        p._r_layout_trial = False
        if original is None:
            p.__dict__.pop('_shared_body', None)
        else:
            p._shared_body = tuple(value*p.dpi/original_dpi for value in original)
