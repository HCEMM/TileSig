"""Write SVG fragments directly and share rectangle definitions across cells."""

from base64 import b64encode
from pathlib import Path
from stat import S_IMODE, S_ISREG
from tempfile import TemporaryDirectory
from xml.sax.saxutils import quoteattr

from .vector_grid import colour_index_rows


_COMPACT_GRID_MIN_CELLS = 4096


class _SvgSink:
    def __init__(self, stream):
        self.write = stream.write
        self._palettes = {}

    def write_image(self, x, y, width, height, png):
        payload = b64encode(png).decode('ascii')
        self.write(f'<image x="{x}" y="{y}" width="{width}" height="{height}" '
                   f'preserveAspectRatio="none" xlink:href="data:image/png;base64,{payload}"/>')

    def write_vector_grid(self, x, y, cw, ch, values, lo, hi, palette_rgb):
        if values.size < _COMPACT_GRID_MIN_CELLS:
            return False
        palette = palette_rgb.tobytes()
        links = self._palettes.get(palette)
        if links is None:
            ids = [f'sm{len(self._palettes)}-{index:x}' for index in range(len(palette_rgb))]
            definition = ''.join(f'<rect id="{id_}" width="1" height="1" fill="#{rgb.tobytes().hex()}"/>'
                                 for id_, rgb in zip(ids, palette_rgb))
            self.write(f'<defs>{definition}</defs>\n')
            links = tuple(f' xlink:href="#{id_}"/>' for id_ in ids)
            self._palettes[palette] = links

        self.write(f'<g transform="translate({x} {y}) scale({cw} {ch})">\n')
        columns = tuple(f'<use x="{column}"' for column in range(values.shape[1]))
        for row, indices in enumerate(colour_index_rows(values, lo, hi)):
            cells = ''.join(column + links[index] for column, index in zip(columns, indices))
            self.write(f'<g transform="translate(0 {row})">{cells}</g>\n')
        self.write('</g>\n')


def save_vector_svg(path, width, height, dpi, font_family, draw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def write_file(destination):
        with destination.open('w', encoding='utf-8', newline='\n') as stream:
            sink = _SvgSink(stream)
            sink.write('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                       f'width="{width / dpi * 25.4}mm" height="{height / dpi * 25.4}mm" '
                       f'viewBox="0 0 {width} {height}" font-family={quoteattr(font_family)}>')
            draw(sink)
            sink.write('</svg>')

    try:
        existing = path.lstat()
    except FileNotFoundError:
        existing = None
    # Preserve link and device semantics, including writes to an open file descriptor.
    if existing is not None and (not S_ISREG(existing.st_mode) or existing.st_nlink > 1):
        write_file(path)
        return
    with TemporaryDirectory(prefix='.tilesig-svg-', dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        write_file(temporary)
        if existing is not None:
            temporary.chmod(S_IMODE(existing.st_mode))
        temporary.replace(path)
