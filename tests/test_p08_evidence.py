"""Saved native equivalence and equal-work storage-specific memory evidence."""
import json,re,hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
import pytest
from PIL import Image,ImageChops
BASE=Path(__file__).resolve().parents[1]/'validation/p08'


def test_native_source_packet_matches_dense_pixels_and_physical_geometry():
    cases=json.loads((BASE/'cases.json').read_text());assert len(cases)==12
    for c in cases:
        stem=BASE/f"python-{c['case']}-{c['dpi']}"
        assert c['body_width_mm']==pytest.approx(80) and c['body_height_mm']==pytest.approx(55)
        w,h=c['size']['width_mm'],c['size']['height_mm'];dpi=c['dpi']
        svg=ET.parse(str(stem)+'.svg').getroot()
        assert float(svg.attrib['width'][:-2])==pytest.approx(w) and float(svg.attrib['height'][:-2])==pytest.approx(h)
        png=Image.open(str(stem)+'.png').convert('RGB')
        assert png.size==tuple(round(x/25.4*dpi) for x in (w,h))
        dense=Image.open(BASE/f"dense-{c['case']}-{dpi}.png").convert('RGB')
        assert png.size==dense.size and ImageChops.difference(png,dense).getbbox() is None
        box=re.search(rb'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]',Path(str(stem)+'.pdf').read_bytes())
        assert box and float(box[1])==pytest.approx(w/25.4*72,abs=.02) and float(box[2])==pytest.approx(h/25.4*72,abs=.02)
        np.testing.assert_allclose(c['values'],c['dense_values'],rtol=2e-4,atol=2e-5)


def test_equal_work_benchmarks_keep_geometry_processing_and_probe_values():
    records=[json.loads(p.read_text()) for p in BASE.glob('benchmark-*.json') if p.name!='benchmark-summary.json']
    assert len(records)==10
    for rows in (500,2000):
        group=[r for r in records if r['shape']==[rows,4000]];assert len(group)==5
        baseline=next(r for r in group if r['kind']=='dense_dataframe')
        for r in group:
            assert r['requested']==baseline['requested'] and r['canvas']==baseline['canvas']
            np.testing.assert_allclose(r['probe'],baseline['probe'],rtol=2e-4,atol=2e-5)
            np.testing.assert_allclose([r['vmin'],r['vmax']],[baseline['vmin'],baseline['vmax']],rtol=2e-4,atol=2e-5)
            if r['memory_report']:
                m=r['memory_report'];assert m['path']=='bounded source'
                assert m['max_read_cells']<=m['block_bytes']//32
                assert r['peak_increment_mib']<=(m['block_bytes']+m['workspace_bytes'])/1024**2
    # Across4x as many cells, the recorded source working peaks stay bounded;
    # timings are evidence only, never a regression test for execution speed.
    for kind in ('dense_source','csr_source','backed_csr_source','backed_dense_source'):
        small=next(r for r in records if r['kind']==kind and r['shape'][0]==500)
        large=next(r for r in records if r['kind']==kind and r['shape'][0]==2000)
        assert large['peak_increment_mib']<=small['peak_increment_mib']+32


def test_p08_manifest_records_current_source_and_all_cases():
    evidence=json.loads((BASE/'benchmark-summary.json').read_text())
    assert evidence['cases']==10 and evidence['source_hashes_current']
    assert evidence['comparison']=='equal input, processing and geometry; storage modes reported separately'
