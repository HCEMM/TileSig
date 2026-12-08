"""Matrix-track labels must remain visible outside every sibling colour band."""
import re
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

import tilesig as ts
from tilesig.decorations import components
from tilesig.name_layout import envelope


@pytest.mark.parametrize('side', ['left', 'right'])
@pytest.mark.parametrize('dpi', [96, 150])
def test_matrix_annotation_names_do_not_intersect_sibling_bands(tmp_path, side, dpi):
    values = pd.DataFrame(np.arange(24).reshape(6, 4))
    calibration = pd.DataFrame(np.linspace(0, 1, 18).reshape(6, 3),
                               columns=['Offset', 'Gain', 'Drift'])
    annotation = ts.rowAnnotation(
        Calibration=ts.anno_simple(calibration, which='row',
                                   col=ts.colorRamp2([0, 1], ['white', 'blue'])),
        Line=['A'] * 3 + ['B'] * 3, simple_anno_size=4,
        show_legend=False)
    plot = ts.Heatmap(values, **{side + '_annotation': annotation},
                      row_cluster=False, col_cluster=False, z_score=False,
                      show_heatmap_legend=False, use_gpu=False, dpi=dpi)
    path = tmp_path / 'matrix-names.svg'
    plot.save(path)
    root = ET.parse(path).getroot()
    view_width, view_height = map(float, root.attrib['viewBox'].split()[2:])
    panels = [(x, y, x + w, y + h) for key, (x, y, w, h) in components(plot).items()
              if key.startswith(side + '_annotation:')]
    labels = []
    for element in root.iter():
        if not element.tag.endswith('text') or element.text not in ('Offset', 'Gain', 'Drift', 'Line'):
            continue
        transform = element.get('transform', '')
        rotation = re.search(r'rotate\(([-\d.]+)', transform)
        node = dict(text=element.text, x=float(element.get('x')), y=float(element.get('y')),
                    size=float(element.get('font-size')), anchor=element.get('text-anchor'),
                    rotation=float(rotation[1]) if rotation else 0,
                    family=element.get('font-family', plot._appearance.font_family))
        box = envelope(node, plot._appearance.font_family)
        assert box[0] >= 0 and box[1] >= 0 and box[2] <= view_width and box[3] <= view_height
        for panel in panels:
            assert min(box[2], panel[2]) <= max(box[0], panel[0]) or min(box[3], panel[3]) <= max(box[1], panel[1]), (element.text, box, panel)
        labels.append(element.text)
    assert sorted(labels) == ['Drift', 'Gain', 'Line', 'Offset']
