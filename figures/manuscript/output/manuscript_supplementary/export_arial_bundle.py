"""Export the assembled 14-page TileSig manuscript as a 32-file PDF/SVG bundle."""

import argparse
from difflib import SequenceMatcher
from hashlib import file_digest
import json
from math import isclose
import os
from pathlib import Path
import re
from shutil import copyfile, which
import subprocess
from tempfile import TemporaryDirectory
import unicodedata
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter


HERE = Path(__file__).resolve().parent
DEFAULT_PDF = HERE.parent / "pdf/TileSig_manuscript_compact_2026-12-01.pdf"
MASTER = "TileSig_manuscript_Arial"
PAGES = (
    ("Graphical_abstract", "Graphical abstract"),
    ("Figure_1_TCGA_CrossNN", "Figure 1 · TCGA and CrossNN"),
    ("Figure_2_Fetal_lung_multiome", "Figure 2 · Fetal lung multiome"),
    ("Figure_3_Benchmark_table", "Figure 3 · Benchmark table"),
    ("Figure_S1_Capper", "Figure S1 · Capper"),
    ("Figure_S2_NSCLC_multiome", "Figure S2 · NSCLC multiome"),
    ("Figure_S3A_Synthetic_PNG", "Figure S3A · Synthetic PNG"),
    ("Figure_S3B_PDF_SVG_export", "Figure S3B · PDF and SVG export"),
    ("Figure_S3C_Fetal_lung_RNA", "Figure S3C · Fetal lung RNA"),
    ("Figure_S3D_Real_data_ordering", "Figure S3D · Real-data ordering"),
    ("Table_S1_Synthetic_PNG", "Table S1 · Synthetic PNG"),
    ("Table_S2_PDF_SVG_export", "Table S2 · PDF and SVG export"),
    ("Table_S3_Fetal_lung_RNA", "Table S3 · Fetal lung RNA"),
    ("Table_S4_Real_data_ordering", "Table S4 · Real-data ordering"),
)
SVG = "{http://www.w3.org/2000/svg}"
INK = "{http://www.inkscape.org/namespaces/inkscape}"
SOD = "{http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd}"
XLINK = "{http://www.w3.org/1999/xlink}"
for prefix, namespace in (("", SVG), ("inkscape", INK), ("sodipodi", SOD), ("xlink", XLINK)):
    ET.register_namespace(prefix, namespace[1:-1])

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
RECTANGLE = re.compile(rf"M ({NUMBER}),({NUMBER}) H ({NUMBER}) V ({NUMBER}) H ({NUMBER}) [Zz]")
LIGATURES = {"ff": "ﬀ", "fi": "ﬁ", "fl": "ﬂ", "ffi": "ﬃ", "ffl": "ﬄ"}


def command(args, *, env=None):
    result = subprocess.run(args, env=env, capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {result.stderr.strip()}")
    return result.stdout


def inkscape_command(profile, executable):
    launcher = executable or which("inkscape")
    if launcher is None:
        raise FileNotFoundError("Inkscape 1.4 is required for editable multipage SVG export")
    profile.mkdir()
    env = dict(os.environ, INKSCAPE_PROFILE_DIR=str(profile), GIO_USE_VFS="local")
    if not executable and Path(launcher) == Path("/snap/bin/inkscape"):
        snap = Path("/snap/inkscape/current")
        launcher = str(snap / "bin/inkscape")
        libraries = [snap / "lib", snap / "usr/lib", snap / "usr/lib/x86_64-linux-gnu"]
        pcre = Path("/snap/core22/current/usr/lib/x86_64-linux-gnu/libpcre.so.3")
        if pcre.is_file():
            fallback = profile / "libraries"
            fallback.mkdir()
            (fallback / pcre.name).symlink_to(pcre)
            libraries.insert(0, fallback)
        env.update(LD_LIBRARY_PATH=os.pathsep.join(map(str, libraries)), INKSCAPE_DATADIR=str(snap / "share"))
    return launcher, env


def pdf_text(path, page):
    return command(["pdftotext", "-f", str(page), "-l", str(page), "-raw", str(path), "-"])


def check_fonts(pdf):
    fonts = [row.split() for row in command(["pdffonts", str(pdf)]).splitlines()[2:]]
    if not fonts or any("Arial" not in row[0] or row[-5] != "yes" for row in fonts):
        raise ValueError(f"Expected embedded Arial fonts in {pdf}")


def write_pdf(path, pages, title, *, bookmarks=()):
    with PdfWriter() as writer:
        for page in pages:
            writer.add_page(page)
        for ix, bookmark in enumerate(bookmarks):
            writer.add_outline_item(bookmark, ix)
        writer.add_metadata({"/Title": title})
        writer.write(path)
    with path.open("rb") as stream:
        result = PdfReader(stream)
        for saved, original in zip(result.pages, pages, strict=True):
            assert saved.get_contents().get_data() == original.get_contents().get_data(), path
            assert saved.mediabox == original.mediabox and saved.cropbox == original.cropbox, path
    check_fonts(path)


def css(node):
    return {key.strip(): value.strip() for part in node.get("style", "").split(";")
            if ":" in part for key, value in (part.split(":", 1),)}


def remove_page_matte(layer, page):
    """Remove Inkscape's imported full-page fill and retain all interior fills."""
    x, y, width, height = (float(page.get(key)) for key in ("x", "y", "width", "height"))
    expected = (x, y, x + width, y + height)
    for node in layer:
        rectangle = RECTANGLE.fullmatch(node.get("d", ""))
        style = css(node)
        if (rectangle is None or not re.fullmatch(r"#[0-9a-fA-F]{6}", style.get("fill", ""))
                or float(style.get("fill-opacity", "1")) != 1 or style.get("stroke", "none") != "none"):
            continue
        a, b, right, bottom, left = map(float, rectangle.groups())
        if not isclose(a, left, abs_tol=.01):
            continue
        transform = node.get("transform", "")
        terms = tuple(map(float, re.findall(NUMBER, transform)))
        if transform.startswith("matrix(") and len(terms) == 6 and terms[1:3] == (0, 0):
            sx, _, _, sy, tx, ty = terms
        elif transform.startswith("scale(") and len(terms) == 1:
            sx = sy = terms[0]
            tx = ty = 0
        elif not transform:
            sx = sy = 1
            tx = ty = 0
        else:
            continue
        horizontal = sorted((a * sx + tx, right * sx + tx))
        vertical = sorted((b * sy + ty, bottom * sy + ty))
        bounds = (horizontal[0], vertical[0], horizontal[1], vertical[1])
        if all(isclose(actual, target, abs_tol=.02) for actual, target in zip(bounds, expected, strict=True)):
            layer.remove(node)
            return style["fill"]
    return "#ffffff"


def normalized(text):
    return "".join(unicodedata.normalize("NFKC", text).split())


def verify_svg_text(layer, expected, label):
    text = [node for node in layer.iter(f"{SVG}text") if "".join(node.itertext()).strip()]
    fonts = {style["font-family"].strip(" '\"") for node in layer.iter()
             if "font-family" in (style := css(node))}
    if not text or fonts != {"Arial"}:
        raise ValueError(f"Expected editable Arial text on {label}; found {fonts}")
    present = normalized("".join("".join(node.itertext()) for node in text))
    expected = normalized(expected)
    if present == expected:
        return len(text), 0

    # Inkscape's internal PDF importer can omit the final letter of an
    # embedded ligature. Restore the single glyph at its recorded position.
    locations = [(node, ix) for parent in text for node in parent.iter()
                 for ix, char in enumerate(node.text or "") for _ in normalized(char)]
    patches = []
    for tag, start, _, src_start, src_end in SequenceMatcher(None, present, expected, autojunk=False).get_opcodes():
        if tag != "insert" or start == 0 or len(locations) != len(present):
            continue
        node, offset = locations[start - 1]
        ligature = normalized(node.text[offset]) + expected[src_start:src_end]
        if ligature in LIGATURES:
            patches.append((node, offset, LIGATURES[ligature]))
    for node, offset, ligature in patches:
        node.text = node.text[:offset] + ligature + node.text[offset + 1:]
    actual = normalized("".join("".join(node.itertext()) for node in text))
    if actual != expected:
        prefix = 0
        while prefix < min(len(actual), len(expected)) and actual[prefix] == expected[prefix]:
            prefix += 1
        raise ValueError(f"SVG text differs on {label}: {actual[prefix:prefix + 30]!r} vs. "
                         f"{expected[prefix:prefix + 30]!r}")
    return len(text), len(patches)


def export_svg(pdf, path, labels, expected_text, launcher, env):
    page_list = ",".join(str(i) for i in range(1, len(labels) + 1))
    command([launcher, f"--pages={page_list}", "--pdf-font-strategy=keep",
             f"--export-filename={path}", str(pdf)], env=env)
    tree = ET.parse(path)
    root = tree.getroot()
    root.set(f"{SOD}docname", path.name)
    root.find(f"{SOD}namedview").set(f"{INK}pageopacity", "0.0")
    pages = list(root.iter(f"{INK}page"))
    layers = [layer for layer in root if layer.get(f"{INK}groupmode") == "layer"]
    ids = [node.get("id") for node in root.iter() if node.get("id")]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Repeated IDs in {path}")
    metadata = []
    for page, layer, label, content, source in zip(pages, layers, labels, expected_text,
                                                   PdfReader(pdf).pages, strict=True):
        dimensions = [float(page.get(key)) for key in ("width", "height")]
        original = [float(source.cropbox.width) * 4 / 3, float(source.cropbox.height) * 4 / 3]
        if not all(isclose(a, b, abs_tol=.02) for a, b in zip(dimensions, original, strict=True)):
            raise ValueError(f"SVG page dimensions differ from PDF on {label}")
        page.set(f"{INK}label", label)
        layer.set(f"{INK}label", label)
        matte = remove_page_matte(layer, page)
        nodes, repairs = verify_svg_text(layer, content, label)
        images = list(layer.iter(f"{SVG}image"))
        if any(not (image.get(f"{XLINK}href") or image.get("href", "")).startswith("data:image/")
               for image in images):
            raise ValueError(f"Image is not embedded on {label}")
        metadata.append(dict(label=label, dimensions_px=dimensions, editable_arial_text_nodes=nodes,
                             repaired_ligatures=repairs, embedded_rasters=len(images), source_matte=matte))
        print(f"{path.name}: {label}, {nodes} editable text objects, {repairs} ligature repairs", flush=True)
    tree.write(path, xml_declaration=True, encoding="utf-8")
    return metadata


def verify_render(pdf, svg, matte, scratch, launcher, env):
    original = scratch / "pdf-preview"
    converted = scratch / "svg-preview.png"
    command(["pdftocairo", "-png", "-singlefile", "-scale-to-x", "1600", "-scale-to-y", "-1",
             str(pdf), str(original)])
    command([launcher, "--export-area-page", "--export-background-opacity=0", "--export-width=1600",
             "--export-png-antialias=3", f"--export-filename={converted}", str(svg)], env=env)
    with Image.open(original.with_suffix(".png")) as original_image, Image.open(converted) as svg_image:
        rgba = svg_image.convert("RGBA")
        p = original_image.convert("RGB")
        width, height = rgba.size
        corners = ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1))
        alpha = rgba.getchannel("A")
        transparent = alpha.histogram()[0] / (width * height)
        if transparent < .01 or all(alpha.getpixel(corner) != 0 for corner in corners):
            raise ValueError(f"The SVG canvas has no transparent margin in {svg}")
        if abs(p.width - width) > 2 or abs(p.height - height) > 2:
            raise ValueError(f"PDF and SVG render sizes differ: {p.size} and {rgba.size} for {svg}")
        rgb = Image.new("RGB", rgba.size, matte)
        rgb.paste(rgba, mask=alpha)
        common = (0, 0, min(p.width, width), min(p.height, height))
        preview = (800, round(common[3] / 2))
        p = p.crop(common).resize(preview, Image.Resampling.LANCZOS)
        rgb = rgb.crop(common).resize(preview, Image.Resampling.LANCZOS)
        hist = ImageChops.difference(p, rgb).convert("L").histogram()
        difference = sum(hist[50:]) / sum(hist)
        if difference > .10:
            raise ValueError(f"Rendered SVG diverges from PDF on {difference:.1%} of pixels for {svg}")
        print(f"  {transparent:.1%} transparent canvas, {difference:.1%} large pixel differences against PDF", flush=True)
        return dict(transparent_canvas_fraction=transparent, render_large_difference_fraction=difference)


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def build(source, destination, executable):
    qa = destination.with_name(f"{destination.name}_qa.json")
    if destination.exists() or qa.exists():
        raise FileExistsError(f"Choose a new output directory to preserve {destination}")
    original = PdfReader(source)
    if len(original.pages) != len(PAGES):
        raise ValueError(f"Expected {len(PAGES)} manuscript pages, got {len(original.pages)}")
    check_fonts(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".arial-export-", dir=destination.parent) as temp:
        scratch = Path(temp)
        package = scratch / "package"
        pdf_dir, svg_dir = package / "PDF", package / "SVG"
        pdf_dir.mkdir(parents=True)
        svg_dir.mkdir()
        launcher, env = inkscape_command(scratch / "inkscape", executable)
        version = command([launcher, "--version"], env=env).strip()
        print(version, flush=True)
        svg_checks = {}
        labels = tuple(label for _, label in PAGES)
        texts = tuple(pdf_text(source, i) for i in range(1, len(PAGES) + 1))
        for i, ((name, label), content) in enumerate(zip(PAGES, texts, strict=True), 1):
            basename = f"{i:02d}_{name}"
            pdf, svg = pdf_dir / f"{basename}.pdf", svg_dir / f"{basename}.svg"
            write_pdf(pdf, [original.pages[i - 1]], label)
            if pdf_text(pdf, 1) != content:
                raise ValueError(f"Split PDF changes the original text on page {i}")
            (record,) = export_svg(pdf, svg, (label,), (content,), launcher, env)
            record.update(verify_render(pdf, svg, record["source_matte"], scratch, launcher, env))
            svg_checks[str(svg.relative_to(package))] = [record]

        s3 = slice(6, 10)
        pdf, svg = pdf_dir / "Figure_S3_all_panels.pdf", svg_dir / "Figure_S3_all_panels.svg"
        write_pdf(pdf, original.pages[s3], "TileSig | Supplementary Figure S3", bookmarks=labels[s3])
        svg_checks[str(svg.relative_to(package))] = export_svg(pdf, svg, labels[s3], texts[s3], launcher, env)
        combined = package / f"{MASTER}.pdf"
        copyfile(source, combined)
        svg_checks[f"{MASTER}.svg"] = export_svg(combined, package / f"{MASTER}.svg", labels, texts, launcher, env)
        hashes = {str(path.relative_to(package)): sha256(path) for path in sorted(package.rglob("*")) if path.is_file()}
        assert len(hashes) == 32 and hashes[f"{MASTER}.pdf"] == sha256(source)
        receipt = dict(source_pdf=str(source), inkscape_version=version, file_sha256=hashes, svg_checks=svg_checks)
        staged_qa = scratch / "qa.json"
        staged_qa.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        package.rename(destination)
        staged_qa.rename(qa)
    print(f"Verified 32 exports in {destination}\nVerification receipt: {qa}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--output", type=Path, default=HERE / "export_compact")
    parser.add_argument("--inkscape", help="Path to an Inkscape 1.4 executable")
    args = parser.parse_args()
    build(args.source.resolve(), args.output.resolve(), args.inkscape)
