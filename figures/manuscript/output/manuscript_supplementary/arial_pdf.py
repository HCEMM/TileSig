"""Set figure typography to Arial while preserving original PDF text placement."""

from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from pypdf import PdfWriter
from pypdf._cmap import _parse_to_unicode
from pypdf.generic import DecodedStreamObject, NameObject, NumberObject


FONT_DIR = Path("/usr/share/fonts/truetype/msttcorefonts")
ARIAL = {False: FONT_DIR / "Arial.ttf", True: FONT_DIR / "Arial_Bold.ttf"}
LIGATURES = {"fi": "\ufb01", "fl": "\ufb02", "ff": "\ufb00", "ffi": "\ufb03", "ffl": "\ufb04"}


def glyph_characters(pdf_font, original, cid_map):
    mapping, _ = _parse_to_unicode(pdf_font)
    mac = None if cid_map is not None else original["cmap"].getcmap(1, 0).cmap
    characters = defaultdict(list)
    for code, value in mapping.items():
        if not value or value == "\0":
            continue
        number = ord(code)
        if mac is not None:
            if number not in mac:
                continue
            glyph = mac[number]
        else:
            assert number * 2 + 2 <= len(cid_map)
            glyph = original.getGlyphName(int.from_bytes(cid_map[number * 2:number * 2 + 2], "big"))
        characters[glyph].append(LIGATURES.get(value, value))
    return characters


def arial_subset(original_data, pdf_font, cid_map, arial):
    with TTFont(BytesIO(original_data)) as original:
        characters = glyph_characters(pdf_font, original, cid_map)
        old_glyphs = original.getGlyphOrder()
        glyph_set, cmap = arial.getGlyphSet(), arial.getBestCmap()
        units = arial["head"].unitsPerEm
        assert units == original["head"].unitsPerEm
        glyphs, metrics = {}, {}
        letter_map = {}
        for old_name in old_glyphs:
            pen = TTGlyphPen(None)
            advance, _ = original["hmtx"][old_name]
            values = characters.get(old_name, [])
            if values:
                assert len(values[0]) == 1, values
                new_name = cmap[ord(values[0])]
                assert all(cmap[ord(char)] == new_name for char in values), values
                letter_map.update({ord(char): old_name for char in values})
                shape = DecomposingRecordingPen(glyph_set)
                glyph_set[new_name].draw(shape)
                # Keep the original advance and center the new glyph in it.
                # This preserves existing label alignment, including rotated labels.
                shift = (advance - glyph_set[new_name].width) / 2
                shape.replay(TransformPen(pen, (1, 0, 0, 1, shift, 0)))
            glyph = pen.glyph()
            glyph.recalcBounds(None)
            glyphs[old_name] = glyph
            metrics[old_name] = (advance, getattr(glyph, "xMin", 0))

        name_table = arial["name"]
        prefix = "".join(chr(65 + byte % 26) for byte in sha256(original_data).digest()[:6])
        ps_name = name_table.getDebugName(6)
        builder = FontBuilder(units)
        builder.font["head"].macStyle = arial["head"].macStyle
        builder.setupGlyphOrder(old_glyphs)
        builder.setupCharacterMap(letter_map)
        builder.setupGlyf(glyphs)
        builder.setupHorizontalMetrics(metrics)
        builder.setupHorizontalHeader(ascent=arial["hhea"].ascent, descent=arial["hhea"].descent)
        builder.setupNameTable({"familyName": "Arial", "styleName": name_table.getDebugName(2),
                                "fullName": name_table.getDebugName(4), "psName": ps_name,
                                "copyright": name_table.getDebugName(0)})
        os2 = arial["OS/2"]
        builder.setupOS2(sTypoAscender=os2.sTypoAscender, sTypoDescender=os2.sTypoDescender,
                         usWinAscent=os2.usWinAscent, usWinDescent=os2.usWinDescent, fsType=os2.fsType,
                         usWeightClass=os2.usWeightClass, fsSelection=os2.fsSelection)
        builder.setupPost()
        # Keep the embedded font's original character-to-glyph indices. PDF
        # widths, ToUnicode and the CIDToGID map are left as published.
        builder.font["cmap"] = deepcopy(original["cmap"])
        buffer = BytesIO()
        builder.save(buffer)
        return buffer.getvalue(), f"/{prefix}+{ps_name}"


def verify_placeholder_fonts(page, placeholders):
    if not placeholders:
        return
    selected = None
    stack = []
    for values, operator in page.get_contents().operations:
        if operator == b"q":
            stack.append(selected)
        elif operator == b"Q":
            selected = stack.pop()
        elif operator == b"Tf":
            selected = values[0]
        elif selected in placeholders and operator in (b"Tj", b"TJ", b"'", b'"'):
            raise ValueError(f"Unexpected text painted in placeholder font {selected}")


def use_arial(writer: PdfWriter):
    seen = set()
    with TTFont(ARIAL[False]) as regular, TTFont(ARIAL[True]) as bold:
        for page in writer.pages:
            resources = page["/Resources"].get_object().get("/Font")
            if not resources:
                continue
            fonts = resources.get_object()
            placeholders = []
            primary = None
            for key, ref in fonts.items():
                font = ref.get_object()
                base = font["/BaseFont"]
                if base == "/Helvetica":
                    placeholders.append(key)
                    continue
                if "DejaVuSans" in base and ref.idnum not in seen:
                    is_cid = font["/Subtype"] == "/Type0"
                    inner = font["/DescendantFonts"][0].get_object() if is_cid else font
                    desc = inner["/FontDescriptor"]
                    cmap = inner["/CIDToGIDMap"].get_data() if is_cid else None
                    embedded, name = arial_subset(desc["/FontFile2"].get_data(), font, cmap,
                                                  bold if "Bold" in base else regular)
                    stream = DecodedStreamObject()
                    stream.set_data(embedded)
                    stream[NameObject("/Length1")] = NumberObject(len(embedded))
                    desc[NameObject("/FontFile2")] = writer._add_object(stream.flate_encode())
                    for part in (font, inner):
                        part[NameObject("/BaseFont")] = NameObject(name)
                    desc[NameObject("/FontName")] = NameObject(name)
                    seen.add(ref.idnum)
                if "Arial" not in font["/BaseFont"]:
                    raise ValueError(f"Unexpected figure font {font['/BaseFont']}")
                primary = primary or ref
            verify_placeholder_fonts(page, placeholders)
            for key in placeholders:
                assert primary is not None
                fonts[key] = primary


if __name__ == "__main__":
    import sys

    writer = PdfWriter(clone_from=sys.argv[1])
    use_arial(writer)
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    writer.write(sys.argv[2])
