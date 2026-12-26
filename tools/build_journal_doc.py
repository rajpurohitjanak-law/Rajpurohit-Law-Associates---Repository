#!/usr/bin/env python3
"""Build a plain journal-submission manuscript (Word and PDF) from a markdown article.

Usage: python3 -I tools/build_journal_doc.py article.md out_basename

This is for articles sent to law journals and legal publishers. It is deliberately
unbranded: no firm logo, no Weekly Brief header, no issue line, no contact footer.
Times New Roman 12 pt, 1.5 line spacing, justified, 2.54 cm margins, footnotes in
10 pt, centred page number. Markdown conventions: front matter title/subtitle/author;
::: {custom-style="Abstract"} and ::: {custom-style="Keywords"} blocks; level-1 headings
for Parts (write the roman numeral in the heading text); level-2 for sub-parts.
Needs pandoc, python-docx and soffice.
"""
import os, shutil, subprocess, sys, tempfile
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)


def field(run, code):
    for t, txt in (("begin", None), (None, code), ("end", None)):
        if t:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
        run._r.append(e)


def reference(path):
    subprocess.run("pandoc -o '%s' --print-default-data-file reference.docx" % path, shell=True, check=True)
    doc = Document(path)
    st = doc.styles

    def style(name, size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              before=0, after=6, line=1.5, left=0, right=0, small_caps=False):
        try:
            s = st[name]
        except KeyError:
            s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        f = s.font
        f.name, f.size, f.bold, f.italic, f.color.rgb = FONT, Pt(size), bold, italic, BLACK
        f.small_caps = small_caps
        rpr = s.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts"); rpr.append(rf)
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            rf.set(qn("w:" + a), FONT)
        for a in ("asciiTheme", "hAnsiTheme", "cstheme", "eastAsiaTheme"):
            if rf.get(qn("w:" + a)) is not None:
                del rf.attrib[qn("w:" + a)]
        pf = s.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(before), Pt(after), line
        pf.left_indent, pf.right_indent = Cm(left), Cm(right)
        pf.alignment = align
        return s

    C, L = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    for n in ("Normal", "Body Text", "First Paragraph"):
        style(n)
    style("Compact", after=3)
    style("Title", size=14, bold=True, align=C, before=0, after=6, line=1.2)
    style("Subtitle", size=12, italic=True, align=C, after=6, line=1.2)
    style("Author", size=12, align=C, after=18, line=1.2)
    style("Abstract", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=1, right=1, after=6, line=1.15)
    style("Keywords", size=11, align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=1, right=1, after=18, line=1.15)
    style("Heading 1", size=12, bold=True, align=L, before=18, after=6, line=1.2)
    style("Heading 2", size=12, italic=True, align=L, before=12, after=4, line=1.2)
    style("Heading 3", size=12, italic=True, align=L, before=8, after=3, line=1.2)
    style("Block Text", size=11, left=1, right=1, line=1.15)
    style("Footnote Text", size=10, after=2, line=1.0)
    style("Bio", size=11, italic=True, before=18, line=1.15)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.54)
    for p in list(doc.paragraphs):
        p._p.getparent().remove(p._p)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(); r.font.name, r.font.size = FONT, Pt(10)
    field(r, "PAGE")
    doc.save(path)


def main(md, base):
    tmp = tempfile.mkdtemp()
    ref = os.path.join(tmp, "ref.docx")
    reference(ref)
    subprocess.run(["pandoc", md, "-f", "markdown", "-o", base + ".docx", "--reference-doc", ref], check=True)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, base + ".docx"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.copy(os.path.join(tmp, os.path.basename(base) + ".pdf"), base + ".pdf")
    print("wrote", base + ".docx", base + ".pdf")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
