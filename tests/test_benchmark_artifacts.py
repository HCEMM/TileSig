"""Evidence finalization must reject corrupted images and missing raw results."""
from pathlib import Path
import importlib.util,json
import numpy as np
from PIL import Image
import pytest

ROOT=Path(__file__).resolve().parents[1]
def module(name):
    path=ROOT/'validation/p10'/f'{name}.py';s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def test_raster_probes_reject_blank_picture_even_with_correct_matrix(tmp_path):
    x=np.array([[0,1,2],[2,1,0]],dtype='<f4');x.T.tofile(tmp_path/'actual.f32')
    palette=np.array([[0,0,1],[1,1,1],[1,0,0]],float);np.save(tmp_path/'palette.npy',palette)
    c=dict(display_shape=[2,3],palette=str(tmp_path/'palette.npy'),limits=[0,2]);r=dict(body_bbox_px=[0,0,90,60])
    Image.new('RGB',(90,60),'white').save(tmp_path/'output.png')
    assert not module('image_probes').probe(c,r,tmp_path)['raster_probe_pass']
    image=np.repeat(np.repeat(np.rint(palette[x.astype(int)]*255).astype('uint8'),30,0),30,1)
    Image.fromarray(image).save(tmp_path/'output.png')
    assert module('image_probes').probe(c,r,tmp_path)['raster_probe_pass']

def test_fractional_body_boundary_is_compared_to_its_physical_pixel_coverage(tmp_path):
    x=np.zeros((1,1),dtype='<f4');x.tofile(tmp_path/'actual.f32')
    palette=np.array([[0,0,1],[1,1,1],[1,0,0]],float);np.save(tmp_path/'palette.npy',palette)
    c=dict(display_shape=[1,1],palette=str(tmp_path/'palette.npy'),limits=[0,2]);r=dict(body_bbox_px=[1.4,1.2,1,1])
    image=np.full((5,5,3),255,dtype='uint8')
    for yy in range(5):
        for xx in range(5):
            alpha=max(0,min(xx+1,2.4)-max(xx,1.4))*max(0,min(yy+1,2.2)-max(yy,1.2))
            image[yy,xx]=np.rint(alpha*np.array([0,0,255])+(1-alpha)*255)
    Image.fromarray(image).save(tmp_path/'output.png')
    result=module('image_probes').probe(c,r,tmp_path)
    assert result['raster_probe_pass']
    assert result['max_opaque_neighborhood_rgb_error']>24
    Image.new('RGB',(5,5),'white').save(tmp_path/'output.png')
    assert not module('image_probes').probe(c,r,tmp_path)['raster_probe_pass']

def test_native_raster_blit_uses_its_documented_integer_rounding(tmp_path):
    np.zeros((1,1),dtype='<f4').tofile(tmp_path/'actual.f32')
    np.save(tmp_path/'palette.npy',np.array([[0,0,1],[1,1,1],[1,0,0]],float))
    c=dict(display_shape=[1,1],palette=str(tmp_path/'palette.npy'),limits=[0,2])
    r=dict(engine='native',body_bbox_px=[1.4,1.2,1,1]);image=np.full((5,5,3),255,dtype='uint8');image[1,1]=[0,0,255]
    Image.fromarray(image).save(tmp_path/'output.png')
    assert module('image_probes').probe(c,r,tmp_path)['raster_probe_pass']
    Image.new('RGB',(5,5),'white').save(tmp_path/'output.png')
    assert not module('image_probes').probe(c,r,tmp_path)['raster_probe_pass']

def test_completed_state_cannot_substitute_for_missing_or_changed_raw_artifacts(tmp_path):
    r=dict(status='complete',output_sha256='anything')
    with pytest.raises(ValueError,match='missing'):module('finalize').verify_artifacts(tmp_path,r)
    (tmp_path/'result.json').write_text(json.dumps(r));(tmp_path/'worker.json').write_text('{}')
    (tmp_path/'actual.f32').write_bytes(b'1234');(tmp_path/'output.png').write_bytes(b'changed')
    with pytest.raises(ValueError,match='hash'):module('finalize').verify_artifacts(tmp_path,r)

def test_worker_measurements_cannot_disagree_with_ranked_result(tmp_path):
    import hashlib
    (tmp_path/'output.png').write_bytes(b'png');(tmp_path/'actual.f32').write_bytes(b'data')
    r=dict(status='complete',output_sha256=hashlib.sha256(b'png').hexdigest(),measured_seconds=4.,internal_measured_seconds=3.,engine='native')
    (tmp_path/'result.json').write_text(json.dumps(r));(tmp_path/'worker.json').write_text(json.dumps(dict(engine='native',measured_seconds=1.)))
    with pytest.raises(ValueError,match='worker'):module('finalize').verify_artifacts(tmp_path,r)

def test_summary_rejects_timings_or_artifacts_changed_after_verification(tmp_path):
    import hashlib
    m=module('summarize_benchmark');base=tmp_path/'bench';(base/'results').mkdir(parents=True);vp=tmp_path/'validation/p10';vp.mkdir(parents=True)
    state=dict(fingerprint='source',runs={'one':{'measured_seconds':1.}});cp=base/'results/checkpoint.json';cp.write_text(json.dumps(state))
    artifact=tmp_path/'raw';artifact.write_bytes(b'original')
    manifest=vp/'benchmark-artifact-sha256.json';manifest.write_text(json.dumps({'raw':hashlib.sha256(b'original').hexdigest()}))
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (vp/'post-verification.json').write_text(json.dumps(dict(status='verified',source_fingerprint='source',checkpoint_sha256=sha(cp),artifact_manifest_sha256=sha(manifest))))
    assert m.verified_state(tmp_path,base)==state
    state['runs']['one']['measured_seconds']=.000001;cp.write_text(json.dumps(state))
    with pytest.raises(ValueError,match='checkpoint'):m.verified_state(tmp_path,base)
    state['runs']['one']['measured_seconds']=1.;cp.write_text(json.dumps(state));artifact.unlink()
    with pytest.raises(ValueError,match='artifact'):m.verified_state(tmp_path,base)
