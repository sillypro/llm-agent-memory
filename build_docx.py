"""Generate a well-formatted Chinese academic DOCX report from the MD file."""
import subprocess
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MD_FILE = os.path.join(BASE_DIR, "SX2524022-王宣-Agent-Memory.md")
DOCX_FILE = os.path.join(BASE_DIR, "SX2524022-王宣-Agent-Memory.docx")


def set_font(run, zh_font="宋体", en_font="Times New Roman", size_pt=12, bold=False):
    run.font.name = en_font
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), zh_font)
    run._element.rPr.get_or_add_rFonts().set(qn("w:ascii"), en_font)
    run._element.rPr.get_or_add_rFonts().set(qn("w:hAnsi"), en_font)


def set_para_spacing(para, before=0, after=6, line=20, first_indent_chars=0):
    pf = para.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = Pt(line)
    if first_indent_chars:
        # 2 chars indent at 12pt = 24pt
        pf.first_line_indent = Pt(12 * first_indent_chars)


def make_reference_doc():
    """Create a reference.docx with proper Chinese academic styles."""
    doc = Document()

    # Page margins (standard A4 Chinese paper: top/bottom 2.54cm, left/right 3.17cm)
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)
        section.page_width = Cm(21)
        section.page_height = Cm(29.7)

    # --- Normal (body text) ---
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = Pt(20)
    normal._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")

    # --- Heading 1 ---
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(16)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor(0, 0, 0)
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(9)
    h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h1._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

    # --- Heading 2 ---
    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(14)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor(0, 0, 0)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(7)
    h2._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

    # --- Heading 3 ---
    h3 = doc.styles["Heading 3"]
    h3.font.name = "Times New Roman"
    h3.font.size = Pt(12)
    h3.font.bold = True
    h3.font.color.rgb = RGBColor(0, 0, 0)
    h3.paragraph_format.space_before = Pt(12)
    h3.paragraph_format.space_after = Pt(6)
    h3._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

    # --- Table styles ---
    try:
        table_style = doc.styles["Table Grid"]
        table_style.font.size = Pt(10.5)
        table_style._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
    except Exception:
        pass

    ref_path = os.path.join(BASE_DIR, "reference.docx")
    doc.save(ref_path)
    return ref_path


def post_process_docx(path):
    """Apply additional formatting fixes to the pandoc-generated DOCX."""
    doc = Document(path)

    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.17)
        section.right_margin = Cm(3.17)

    for para in doc.paragraphs:
        style_name = para.style.name

        # Fix font for all runs
        for run in para.runs:
            if not run.font.name or run.font.name in ("Calibri", "Arial", "Calibri (Body)"):
                run.font.name = "Times New Roman"
            if not run._element.rPr.get_or_add_rFonts().get(qn("w:eastAsia")):
                run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")

        # Body text: add first-line indent for Chinese paragraphs
        if style_name == "Normal" or style_name == "Body Text":
            text = para.text.strip()
            # Add 2-char indent for Chinese paragraphs (not blockquotes, not captions)
            if text and any('一' <= c <= '鿿' for c in text):
                if not text.startswith(("-", "•", "|", ">")):
                    para.paragraph_format.first_line_indent = Pt(24)
            para.paragraph_format.space_after = Pt(6)
            para.paragraph_format.line_spacing = Pt(20)

        # Headings
        elif "Heading 1" in style_name:
            para.paragraph_format.space_before = Pt(18)
            para.paragraph_format.space_after = Pt(9)
            for run in para.runs:
                run.font.size = Pt(16)
                run.font.bold = True
                run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

        elif "Heading 2" in style_name:
            para.paragraph_format.space_before = Pt(14)
            para.paragraph_format.space_after = Pt(7)
            for run in para.runs:
                run.font.size = Pt(14)
                run.font.bold = True
                run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

        elif "Heading 3" in style_name:
            para.paragraph_format.space_before = Pt(12)
            para.paragraph_format.space_after = Pt(6)
            for run in para.runs:
                run.font.size = Pt(12)
                run.font.bold = True
                run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "黑体")

        # Block quotes (used for image captions and notes)
        elif "Block Text" in style_name or "Quote" in style_name:
            para.paragraph_format.space_before = Pt(4)
            para.paragraph_format.space_after = Pt(4)
            para.paragraph_format.left_indent = Pt(24)

    # Fix table font
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.space_before = Pt(2)
                    para.paragraph_format.space_after = Pt(2)
                    for run in para.runs:
                        if not run.font.size:
                            run.font.size = Pt(10.5)
                        run._element.rPr.get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
                        if not run.font.name or run.font.name in ("Calibri", "Arial"):
                            run.font.name = "Times New Roman"

    doc.save(path)
    print(f"Post-processed: {path}")


def build():
    print("Step 1: Creating reference.docx ...")
    ref_path = make_reference_doc()

    print("Step 2: Running pandoc ...")
    result = subprocess.run(
        [
            "pandoc",
            MD_FILE,
            "-o", DOCX_FILE,
            "--reference-doc", ref_path,
            "--standalone",
            f"--resource-path={BASE_DIR}",
        ],
        capture_output=True,
        text=True,
        cwd=BASE_DIR,
    )
    if result.returncode != 0:
        print("pandoc stderr:", result.stderr)
        raise RuntimeError("pandoc failed")
    print(f"pandoc output: {DOCX_FILE}")

    print("Step 3: Post-processing DOCX ...")
    post_process_docx(DOCX_FILE)

    # Clean up reference.docx
    os.remove(ref_path)
    print("Done.")


if __name__ == "__main__":
    build()
