"""TileSig1 has static heatmap exports; interaction is deferred to TileSig2."""
from dataclasses import fields
import xml.etree.ElementTree as ET
import numpy as np
import pandas as pd
import pytest
import tilesig as ts

RETIRED={'interactive':True,'interactive_max_cells':0,'interactive_precision':3,'interactive_fontsize':16}

@pytest.mark.parametrize('key,value',list(RETIRED.items())+[('interactive',False)])
@pytest.mark.parametrize('entry',['config','dense','legacy','source'])
def test_retired_interaction_options_are_rejected(key,value,entry):
    data=pd.DataFrame([[1.,2.],[3.,4.]])
    with pytest.raises(TypeError,match=key):
        if entry=='config':ts.HeatmapConfig(**{key:value})
        elif entry=='legacy':ts.ClusterMapPlotter(df=data,**{key:value})
        elif entry=='source':ts.SourceHeatmap(ts.as_matrix_source(data),**{key:value})
        else:ts.Heatmap(data,**{key:value})

@pytest.mark.parametrize('key,value',RETIRED.items())
def test_retired_yaml_fields_are_unknown(tmp_path,key,value):
    import yaml
    p=tmp_path/'old.yaml';p.write_text(yaml.safe_dump({key:value}))
    with pytest.raises(ValueError,match=key):ts.HeatmapConfig.from_yaml(p)

@pytest.mark.parametrize('key,value',list(RETIRED.items())+[('interactive',False)])
@pytest.mark.parametrize('entry',['dense','legacy','source'])
def test_config_subclasses_cannot_reintroduce_retired_options(key,value,entry):
    from dataclasses import make_dataclass,field
    cfg_type=make_dataclass('OldSettings',[(key,type(value),field(default=value))],bases=(ts.HeatmapConfig,))
    data=pd.DataFrame([[1.,2.],[3.,4.]])
    with pytest.raises(TypeError,match=key):
        if entry=='dense':ts.Heatmap(data,config=cfg_type())
        elif entry=='legacy':ts.ClusterMapPlotter(df=data,config=cfg_type())
        else:ts.SourceHeatmap(ts.as_matrix_source(data),config=cfg_type())

def test_current_config_and_instances_have_no_interaction_api(tmp_path):
    import yaml
    assert not set(RETIRED).intersection(f.name for f in fields(ts.HeatmapConfig))
    path=tmp_path/'static.yaml';ts.HeatmapConfig().to_yaml(path)
    assert not set(RETIRED).intersection(yaml.safe_load(path.read_text()))
    p=ts.Heatmap([[1.,2.]],row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    for key in [*RETIRED,'_interaction_payload','_interactive_cell_count_ok','_write_interactive_layer','_write_interactive_overlay']:
        assert not hasattr(p,key),key
    source=ts.SourceHeatmap(ts.as_matrix_source(np.ones((2,3))),row_cluster=False,col_cluster=False)
    assert not hasattr(source,'_interaction_payload')

@pytest.mark.parametrize('style',['complexheatmap','legacy'])
@pytest.mark.parametrize('rasterized',[False,True])
def test_svg_exports_are_static_and_keep_prepared_data(tmp_path,style,rasterized):
    data=pd.DataFrame([[1.,2.],[3.,4.]],index=['r1','r2'],columns=['c1','c2'])
    p=ts.Heatmap(data,style=style,rasterized=rasterized,row_cluster=False,col_cluster=False,z_score=False,dpi=96)
    path=tmp_path/'static.svg';p.save(path);text=path.read_text()
    ET.fromstring(text)
    assert '<script' not in text and 'hm-cell' not in text and 'hm-tip' not in text and 'hm-pin' not in text
    np.testing.assert_allclose(p._matrix_sorted,data.to_numpy())

@pytest.mark.parametrize('dtype',[np.float32,np.float64])
def test_native_synthetic_adapter_can_construct_static_jobs(dtype):
    from pathlib import Path
    import importlib.util,cv2
    path=Path(__file__).resolve().parents[1]/'benchmarks/synthetic/adapters.py'
    spec=importlib.util.spec_from_file_location('static_native_adapter',path)
    adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
    old=cv2.getNumThreads()
    try:
        data=np.arange(4,dtype=dtype).reshape(2,2)
        plot=adapter.native(data,dict(threads=1,feature_level='L0',body_px=[32,32],dpi=96,limits=[0,3]))
        plot._compute_clustering()
        np.testing.assert_allclose(plot._matrix_sorted,data)
    finally:cv2.setNumThreads(old)
