#!/usr/bin/env python3
"""Build the branded Weekly Brief Word file and PDF from a markdown article.

Usage: python3 -I tools/build_weekly_doc.py article.md out_basename
Writes out_basename.docx (Georgia, opens anywhere) and out_basename.pdf
(Newsreader + Inter, firm navy and gold, logo badge in the header).
Needs pandoc, python-docx, Pillow and soffice.
"""
import os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, GOLD, MUTED, INK = RGBColor(14, 27, 51), RGBColor(166, 126, 40), RGBColor(96, 106, 124), RGBColor(30, 36, 48)
CONTACT = "Janak Rajpurohit, Advocate  |  Rajpurohit Law Associates  |  rajpurohit.office@gmail.com  |  Land Line 07948996598  |  Mobile 9624912346"


def logo(path):
    S = 4
    f1 = ImageFont.truetype(os.path.join(HERE, "fonts", "Newsreader.ttf"), 44 * S)
    try:
        f1.set_variation_by_axes([700])
    except Exception:
        pass
    f2 = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17 * S)
    t2, tr = "LAW ASSOCIATES", 4 * S
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    w1 = probe.textlength("Rajpurohit", font=f1)
    w2 = sum(probe.textlength(c, font=f2) + tr for c in t2) - tr
    bw, bh = int(max(w1, w2) + 68 * S), 132 * S
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=10 * S, fill=(201, 162, 76, 255))
    d.text(((bw - w1) / 2, 22 * S), "Rajpurohit", font=f1, fill=(14, 27, 51, 255))
    x = (bw - w2) / 2
    for c in t2:
        d.text((x, 84 * S), c, font=f2, fill=(14, 27, 51, 255))
        x += probe.textlength(c, font=f2) + tr
    img.resize((bw // 2, bh // 2), Image.LANCZOS).save(path)
    return bw / bh


def border(p, side, color="A67E28", sz=8, space=4):
    pPr = p._p.get_or_add_pPr()
    b = pPr.find(qn("w:pBdr"))
    if b is None:
        b = OxmlElement("w:pBdr")
        pPr.append(b)
    e = OxmlElement("w:" + side)
    for k, v in (("val", "single"), ("sz", str(sz)), ("space", str(space)), ("color", color)):
        e.set(qn("w:" + k), v)
    b.append(e)


def shade(p, fill="F4F0E6"):
    pPr = p._p.get_or_add_pPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto"); s.set(qn("w:fill"), fill)
    pPr.append(s)


def field(run, code):
    for t, txt in (("begin", None), (None, code), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
        run._r.append(e)


def reference(path, serif, sans, logo_png, ratio):
    os.system("pandoc -o '%s' --print-default-data-file reference.docx" % path)
    doc = Document(path)
    st = doc.styles

    def style(name, base=None, font=serif, size=10.5, bold=False, italic=False, color=INK, align=None,
              before=0, after=6, line=1.3, kind=WD_STYLE_TYPE.PARAGRAPH):
        try:
            s = st[name]
        except KeyError:
            s = st.add_style(name, kind)
        if base:
            s.base_style = st[base]
        f = s.font
        f.name, f.size, f.bold, f.italic, f.color.rgb = font, Pt(size), bold, italic, color
        rpr = s.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(qn("w:" + a), font)
        for a in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
            if rf.get(qn("w:" + a)) is not None:
                del rf.attrib[qn("w:" + a)]
        pf = s.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.line_spacing = line
        if align is not None:
            pf.alignment = align
        return s

    J = WD_ALIGN_PARAGRAPH.JUSTIFY
    style("Normal", size=10.5, align=J)
    for n in ("Body Text", "First Paragraph"):
        style(n, size=10.5, align=J, after=7)
    style("Compact", size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT, after=3)
    style("Title", font=serif, size=25, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, before=6, after=6, line=1.1)
    style("Subtitle", font=sans, size=10, bold=True, color=GOLD, align=WD_ALIGN_PARAGRAPH.LEFT, after=10)
    border(st["Subtitle"].element.get_or_add_pPr().getparent() if False else doc.add_paragraph(), "bottom") if False else None
    h1 = style("Heading 1", font=serif, size=15, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, before=16, after=6, line=1.15)
    style("Heading 2", font=serif, size=12, bold=True, color=GOLD, align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=4, line=1.15)
    style("Heading 3", font=serif, size=11, bold=True, italic=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=3)
    # gold rule under main headings
    pPr = h1.element.get_or_add_pPr()
    b = OxmlElement("w:pBdr"); e = OxmlElement("w:bottom")
    for k, v in (("val", "single"), ("sz", "6"), ("space", "3"), ("color", "C9A24C")):
        e.set(qn("w:" + k), v)
    b.append(e); pPr.append(b)
    style("Block Text", font=serif, size=10.5, italic=True, color=MUTED, align=J)
    style("Footnote Text", font=serif, size=8.5, color=MUTED, align=J, after=2, line=1.1)
    il = style("Issue Line", font=sans, size=8.5, bold=True, color=MUTED, align=WD_ALIGN_PARAGRAPH.LEFT, after=1, line=1.1)
    sy = style("Synopsis", font=serif, size=10.5, italic=True, color=NAVY, align=J, before=8, after=10, line=1.35)
    pPr = sy.element.get_or_add_pPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "F4F0E6")
    pPr.append(sh)
    b = OxmlElement("w:pBdr"); e = OxmlElement("w:left")
    for k, v in (("val", "single"), ("sz", "24"), ("space", "8"), ("color", "C9A24C")):
        e.set(qn("w:" + k), v)
    b.append(e); pPr.append(b)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.3)
    sec.top_margin, sec.bottom_margin = Cm(3.0), Cm(2.4)
    sec.header_distance, sec.footer_distance = Cm(1.0), Cm(1.0)
    for p in list(doc.paragraphs):
        p._p.getparent().remove(p._p)

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.4), alignment=2)
    hp.add_run().add_picture(logo_png, height=Cm(1.15))
    r = hp.add_run("\tThe Weekly Brief  ·  Legal Update")
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = sans, Pt(8), True, MUTED
    border(hp, "bottom", sz=10, space=6)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    border(fp, "top", sz=6, space=6)
    r = fp.add_run(CONTACT)
    r.font.name, r.font.size, r.font.color.rgb = sans, Pt(7), MUTED
    p2 = sec.footer.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run("General information based on the author's own reading of the judgments; not legal advice.   Page ")
    r.font.name, r.font.size, r.font.color.rgb = sans, Pt(7), MUTED
    r2 = p2.add_run(); r2.font.name, r2.font.size, r2.font.color.rgb = sans, Pt(7), NAVY
    field(r2, "PAGE")
    doc.save(path)


def main(md, base):
    tmp = tempfile.mkdtemp()
    lg = os.path.join(tmp, "logo.png")
    ratio = logo(lg)
    out = {}
    for tag, serif, sans in (("docx", "Georgia", "Calibri"), ("pdf", "Newsreader", "Inter")):
        ref = os.path.join(tmp, "ref-%s.docx" % tag)
        reference(ref, serif, sans, lg, ratio)
        target = (base + ".docx") if tag == "docx" else os.path.join(tmp, "pdfsrc.docx")
        subprocess.run(["pandoc", md, "-f", "markdown", "-o", target, "--reference-doc", ref], check=True)
        out[tag] = target
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, out["pdf"]],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(os.path.join(tmp, "pdfsrc.pdf"), base + ".pdf")
    print("wrote", base + ".docx", base + ".pdf")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
