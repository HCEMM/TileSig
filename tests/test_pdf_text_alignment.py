"""Native exports must use the same text anchors, including rotated text."""
import shutil
import subprocess
import cv2
import numpy as np
import pytest
from tilesig.unicode_pdf import UnicodePdfSink
from tilesig.png_renderer import OrderedPngSink


@pytest.mark.parametrize('baseline', ['middle','hanging','text-after-edge'])
@pytest.mark.parametrize('rotation', [0,90])
def test_native_pdf_text_bounds_match_png(tmp_path,baseline,rotation):
    executable=shutil.which('pdftoppm')
    if not executable:pytest.skip('Poppler is required to rasterize the native PDF')
    w,h=320,240
    transform=f' transform="rotate({rotation},160,120)"' if rotation else ''
    markup=f'<text x="160" y="120" font-size="24" text-anchor="middle" dominant-baseline="{baseline}"{transform}>Árvíz őű Gy</text>'
    pdf=UnicodePdfSink(w,h,dpi=96);pdf.write(markup)
    pdf.finalize(tmp_path/'text.pdf',w,h)
    png=OrderedPngSink(w,h);png.dpi=96;png.font_family='DejaVu Sans';png.write(markup)
    png.finalize(tmp_path/'native.png',w,h)
    subprocess.run([executable,'-r','96','-png','-singlefile',str(tmp_path/'text.pdf'),str(tmp_path/'pdf')],check=True,capture_output=True)
    def bounds(path):
        im=cv2.imread(str(path));yy,xx=np.where(np.min(im,axis=2)<100)
        return np.array([xx.min(),yy.min(),xx.max(),yy.max()])
    np.testing.assert_allclose(bounds(tmp_path/'pdf.png'),bounds(tmp_path/'native.png'),atol=2)
