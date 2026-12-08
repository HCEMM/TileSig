"""P10 evidence accounting must not turn partial mappings into full parity."""
import importlib.util
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]


def module():
    spec=importlib.util.spec_from_file_location('p10_acceptance',ROOT/'validation/p10/acceptance.py')
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj


def test_final_matrix_covers_unique_namespace_and_all_recorded_formals():
    result=module().build(ROOT)
    assert len(result['symbols'])==210
    assert len({r['r_symbol'] for r in result['symbols']})==210
    runtime=__import__('json').loads((ROOT/'validation/p10/r-runtime-formals.json').read_text())
    assert result['static_formal_count']==904
    assert result['runtime_formal_count']==1023
    assert result['runtime_method_signature_count']==48
    assert all(r['r_runtime_resolved'] for r in result['symbols'])
    for r in result['symbols']:
        assert set(runtime['symbols'][r['r_symbol']]['arguments']).issubset({a['argument'] for a in r['arguments']})
        assert len(r['r_method_signatures'])==len(runtime['symbols'][r['r_symbol']]['methods'])
    for row in result['symbols']:
        assert row['primary_package'] and row['evidence']
        assert all((ROOT/p).exists() for p in row['evidence'])
        assert row['full_R_equivalence_verified'] is False
    assert result['full_R_parity'] is False
    assert result['release_status']=='INCOMPLETE'
    assert result['unresolved_symbols']==['compare_heatmap','compare_heatmap.2','compare_pheatmap']


def test_argument_name_overlap_never_counts_as_verified_semantics():
    result=module().build(ROOT)
    rows=[a for s in result['symbols'] for a in s['arguments']]
    assert any(a['status']=='name_overlap_semantics_unverified' for a in rows)
    assert all(a.get('full_R_semantics_verified') is False for a in rows)


def test_final_evidence_gate_rejects_missing_or_unverified_test_results(tmp_path):
    with pytest.raises(ValueError,match='passing.*suite'):
        module().verify_suite('3 failed, 672 passed in 1.0s')
    with pytest.raises(ValueError,match='passing.*suite'):
        module().verify_suite('not executed')
    assert module().verify_suite('672 passed, 41 warnings in 62.99s')['passed']==672

def test_paired_r_split_reference_labels_have_clear_canvas_margin():
    from PIL import Image
    import numpy as np
    for dpi in [96,150,300]:
        p=ROOT/'validation/p10/packet'/f'r-split-{dpi}.png'
        image=np.asarray(Image.open(p).convert('RGB'));ys,xs=np.where(np.min(image,axis=2)<245)
        assert min(xs.min(),ys.min(),image.shape[1]-1-xs.max(),image.shape[0]-1-ys.max())>=int(dpi/25.4),p
