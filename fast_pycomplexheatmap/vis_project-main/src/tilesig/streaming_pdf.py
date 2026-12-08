"""Stream large vector pages while ReportLab manages fonts and other resources."""

from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryFile
import zlib

from reportlab.pdfbase import pdfdoc

from .unicode_pdf import UnicodePdfSink
from .vector_grid import colour_index_rows


_INDEXED_FILLS = tuple(f'{index} sc\n'.encode('ascii') for index in range(256))


class _StreamingPdfSink(UnicodePdfSink):
    def __init__(self, scratch, width, height, dpi, font_family):
        super().__init__(width, height, dpi, font_family)
        self._scratch = scratch
        self._compressor = zlib.compressobj()
        self._canvas_writer = self._canvas(None, width, height)
        self._palettes = {}
        self._write_commands(self._canvas_writer._preamble.encode('ascii') + b'\n')

    def _write_commands(self, commands):
        self._scratch.write(self._compressor.compress(commands))

    def _flush_canvas(self):
        code = self._canvas_writer._code
        if code:
            self._write_commands(('\n'.join(code) + '\n').encode('latin1'))
            code.clear()

    def _append_op(self, op):
        self._draw_op(self._canvas_writer, self._page_h, op)
        if len(self._canvas_writer._code) >= 4096:
            self._flush_canvas()

    def write_vector_grid(self, x, y, cw, ch, values, lo, hi, palette_rgb):
        """Write opaque cells row by row with local coordinates and indexed fills."""
        self._flush_canvas()
        palette = palette_rgb.tobytes()
        name = self._palettes.setdefault(palette, f'SMGrid{len(self._palettes)}')
        x += self._tx
        y = self._page_h - (y + self._ty)
        # Decimal notation keeps PDF operands valid even for subpixel cell sizes.
        transform = f'q\n/{name} cs\n{cw:.15f} 0 0 {-ch:.15f} {x:.12f} {y:.12f} cm\n'
        self._write_commands(transform.encode('ascii'))
        rectangles = tuple(f'{column} 0 1 1 re f*\n'.encode('ascii')
                           for column in range(values.shape[1]))
        # Keep the original paint order. PDF viewers can map adjacent subpixel
        # rectangles to the same display pixel, making their order observable.
        for row, indices in enumerate(colour_index_rows(values, lo, hi)):
            cells = b''.join(_INDEXED_FILLS[index] + rectangle
                             for index, rectangle in zip(indices, rectangles))
            self._write_commands(f'q\n1 0 0 1 0 {row} cm\n'.encode('ascii') + cells + b'Q\n')
        self._write_commands(b'Q\n')

    def finish(self, output_path):
        self._flush_canvas()
        self._scratch.write(self._compressor.flush())

        canvas = self._canvas_writer
        canvas.showPage()
        document = canvas._doc
        page = document.Pages.pages[0]
        # Let ReportLab build the page resources and cross-references around an
        # empty stream. The full page content remains in the scratch file.
        page.Contents = pdfdoc.PDFStream(content=b'')
        page.check_format(document)
        for palette, name in self._palettes.items():
            page.Resources.ColorSpace[name] = b'[ /Indexed /DeviceRGB 255 <' + palette.hex().encode('ascii') + b'> ]'
        content_id = document.Reference(page.Contents).name
        skeleton = canvas.getpdfdata()
        _replace_page_stream(output_path, document, content_id, skeleton, self._scratch)


def _replace_page_stream(path, document, content_id, skeleton, scratch):
    """Copy the resource objects and the spooled page, then write the adjusted xref."""
    offset = document.idToOffset[content_id]
    stream_ref = pdfdoc.PDFIndirectObject(content_id, document.idToObject[content_id])
    old_end = offset + len(stream_ref.format(document))
    startxref = skeleton.rindex(b'\nstartxref\n')
    old_xref = int(skeleton[startxref:].splitlines()[2])
    stream_length = scratch.tell()
    scratch.seek(0)
    number, generation = document.idToObjectNumberAndVersion[content_id]

    with Path(path).open('wb') as output:
        data = memoryview(skeleton)
        output.write(data[:offset])
        output.write(f'{number} {generation} obj\n<< /Filter /FlateDecode /Length {stream_length} >>\nstream\n'.encode('ascii'))
        copyfileobj(scratch, output, length=1024 * 1024)
        output.write(b'\nendstream\nendobj\n')
        shift = output.tell() - old_end
        output.write(data[old_end:old_xref])

        for object_id, original_offset in document.idToOffset.items():
            if original_offset > offset:
                document.idToOffset[object_id] = original_offset + shift
        ids = [document.numberToId[i] for i in range(1, document.objectcounter + 1)]
        xref = pdfdoc.PDFCrossReferenceTable()
        xref.addsection(0, ids)
        trailer = pdfdoc.PDFTrailer(startxref=output.tell(), Size=len(ids) + 1,
                                   Root=document.Reference(document.Catalog),
                                   Info=document.Reference(document.info), ID=document.ID())
        output.write(xref.format(document))
        output.write(trailer.format(document))


def save_vector_pdf(path, width, height, dpi, font_family, draw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryFile() as scratch:
        sink = _StreamingPdfSink(scratch, width, height, dpi, font_family)
        draw(sink)
        sink.finish(path)
