import numpy as np
import pytest
import xml.etree.ElementTree as ET
import tilesig as ts


def test_text_measurement_helpers_are_physical_unicode_and_rotation_aware():
    assert hasattr(ts,'max_text_width') and hasattr(ts,'max_text_height')
    w=ts.max_text_width(['őű','long label'],gp={'fontsize':12},unit='mm')
    assert w>ts.max_text_width(['őű'],gp={'fontsize':12},unit='mm')
    assert ts.max_text_width('long label',gp={'fontsize':24})>w*1.9
    assert ts.max_text_height('first\nsecond')>ts.max_text_height('first')
    assert ts.max_text_width('long label',rot=90)<ts.max_text_width('long label')


def test_wrapped_textbox_exports_real_colored_unicode_text(tmp_path):
    assert hasattr(ts,'textbox_grob')
    box=ts.textbox_grob(['Árvíztűrő őű words in the first paragraph','Second paragraph & <tag>'],
                         max_width=35,word_wrap=True,add_new_line=True,
                         gp={'col':['#123456','#654321'],'fontsize':[12,10]},round_corners=True)
    width,height=box.measure(dpi=96)
    assert width<45 and height>15
    for fmt in ('svg','png','pdf'):
        path=tmp_path/f'textbox.{fmt}';box.save(path,dpi=96)
        assert path.stat().st_size>100
    root=ET.parse(tmp_path/'textbox.svg').getroot()
    texts=[e for e in root.iter() if e.tag.endswith('text')]
    content=' '.join(e.text or '' for e in texts)
    assert 'őű' in content and '<tag>' in content
    assert {'#123456','#654321'}<={e.attrib['fill'] for e in texts}
    assert any(e.tag.endswith('polygon') for e in root.iter())


def test_textbox_keeps_unwrapped_mode_and_per_segment_styles(tmp_path):
    text=ts.textbox_grob(['one','two'],gp={'fontsize':[10,18],'col':['red','blue']},max_width=100)
    path=tmp_path/'styles.svg';text.save(path,dpi=96)
    nodes=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]
    assert len(nodes)==2 and float(nodes[1].attrib['font-size'])>float(nodes[0].attrib['font-size'])
    with pytest.raises(ValueError,match='max_width'):ts.textbox_grob('text',max_width=-1)


def test_textbox_italic_and_bold_italic_faces_survive_every_native_path(tmp_path):
    box=ts.textbox_grob(['GENE1','GENE2'],gp={'fontface':['italic','bold.italic'],'col':'black'})
    path=tmp_path/'italic.svg';box.save(path,dpi=96)
    text=[e for e in ET.parse(path).getroot().iter() if e.tag.endswith('text')]
    assert all(e.attrib.get('font-style')=='italic' for e in text)
    assert text[1].attrib.get('font-weight')=='bold'
    box.save(tmp_path/'italic.png',dpi=96);box.save(tmp_path/'italic.pdf',dpi=96)
    content=(tmp_path/'italic.pdf').read_bytes()
    assert b'Oblique' in content or b'Italic' in content


def test_fonts_resolve_without_fontconfig_or_system_dejavu(monkeypatch):
    import subprocess
    from pathlib import Path
    from PIL import ImageFont
    from tilesig import style
    original_exists=Path.is_file
    original_font=ImageFont.truetype
    def no_fontconfig(*args,**kwargs):raise FileNotFoundError('no fc-match')
    def exists(path):
        if str(path).startswith('/usr/share/fonts') or str(path).startswith('C:/Windows'):return False
        return original_exists(path)
    def only_paths(name,*args,**kwargs):
        if isinstance(name,str) and '/' not in name:raise OSError('no system font lookup')
        return original_font(name,*args,**kwargs)
    monkeypatch.setattr(subprocess,'run',no_fontconfig)
    monkeypatch.setattr(Path,'is_file',exists);monkeypatch.setattr(ImageFont,'truetype',only_paths)
    style.font_path.cache_clear()
    try:
        for bold,italic in ((False,False),(True,False),(False,True),(True,True)):
            path=style.font_path(bold,'DejaVu Sans',italic)
            assert Path(path).is_file()
    finally:style.font_path.cache_clear()
