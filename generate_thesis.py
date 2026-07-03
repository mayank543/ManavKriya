# generate_thesis.py
"""Generate a B.Tech thesis document (DOCX) from project README and images.
Ensures the final document has at least 30 pages by adding filler content.

Usage:
    python generate_thesis.py
"""

import os
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ---------------------------------------------------------------------------
# Orchestrator
# ---------------------------------------------------------------------------

def main():
    base_dir = Path(__file__).resolve().parent
    readme_path = base_dir / "README.md"
    images_dir = base_dir / "images"
    output_path = base_dir / "Human_Activity_Recognition_Thesis.docx"

    # Load README content
    with open(readme_path, "r", encoding="utf-8") as f:
        readme_text = f.read()
    lines = readme_text.splitlines()

    doc = Document()

    # Title page
    add_title_page(doc)

    # Abstract
    add_abstract(doc, lines)

    # Table of Contents placeholder (Word will generate when fields are updated)
    add_table_of_contents(doc)

    # Introduction
    add_introduction(doc, lines)

    # Methodology (Architecture + Training config table)
    add_methodology(doc, lines, base_dir)

    # Images (validation plots)
    add_images(doc, images_dir, ["val_acc.png", "val_loss.png"])

    # Results and Discussion
    add_results(doc, lines)

    # Conclusion
    add_conclusion(doc, lines)

    # Padding to guarantee at least 30 pages
    add_padding_pages(doc, target_pages=30)

    # Save document
    doc.save(output_path)
    print(f"Thesis document generated at: {output_path}")

# ---------------------------------------------------------------------------
# Workers / Executors
# ---------------------------------------------------------------------------

def add_title_page(doc: Document):
    """Create a centred title page."""
    title = doc.add_heading("Human Activity Recognition using 2D Pose and LSTM", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for line in ["B.Tech Thesis", "Author: Mayank Doholiya", "Date: May 2026"]:
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()


def add_abstract(doc: Document, lines: list):
    """Extract a short abstract from the README and add it."""
    doc.add_heading("Abstract", level=1)
    abstract_parts = []
    for i, line in enumerate(lines):
        if line.startswith("# 🏃"):
            for l in lines[i + 1 : i + 6]:
                if l.strip():
                    abstract_parts.append(l.strip())
            break
    abstract = " ".join(abstract_parts) if abstract_parts else "Abstract not found in README."
    doc.add_paragraph(abstract)
    doc.add_page_break()


def add_table_of_contents(doc: Document):
    """Insert a TOC placeholder. Word updates it when fields are refreshed."""
    doc.add_heading("Table of Contents", level=1)
    p = doc.add_paragraph()
    run = p.add_run()
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'TOC \\o "1-3" \\h \\z \\u')
    run._r.append(fld)
    doc.add_page_break()


def add_introduction(doc: Document, lines: list):
    """Pull the "About the Project" section as introduction."""
    doc.add_heading("Introduction", level=1)
    intro_lines = []
    collect = False
    for line in lines:
        if line.startswith("## 🔬 About the Project"):
            collect = True
            continue
        if collect:
            if line.startswith("##"):
                break
            intro_lines.append(line)
    intro_text = "\n".join(intro_lines).strip()
    doc.add_paragraph(intro_text if intro_text else "Introduction content not found.")
    doc.add_page_break()


def add_methodology(doc: Document, lines: list, base_dir: Path):
    """Add architecture diagram (as pre‑formatted text) and training config table."""
    doc.add_heading("Methodology", level=1)
    arch_start = None
    for i, line in enumerate(lines):
        if line.strip().startswith('```') and "Input:" in line:
            arch_start = i
            break
    if arch_start is not None:
        arch_lines = []
        for l in lines[arch_start + 1 :]:
            if l.strip().startswith('```'):
                break
            arch_lines.append(l)
        doc.add_paragraph("\n".join(arch_lines))
    table_data = extract_markdown_table(lines, "## Training Configuration")
    if table_data:
        add_styled_table(doc, table_data, header=True)
    doc.add_page_break()


def add_images(doc: Document, images_dir: Path, image_names: list):
    """Insert images with captions centred."""
    for img_name in image_names:
        img_path = images_dir / img_name
        if img_path.is_file():
            caption = img_name.replace('_', ' ').replace('.png', '').title()
            doc.add_paragraph(caption).alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_picture(str(img_path), width=Inches(5))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()


def add_results(doc: Document, lines: list):
    """Add results table extracted from README."""
    doc.add_heading("Results and Discussion", level=1)
    table_data = extract_markdown_table(lines, "## Results")
    if table_data:
        add_styled_table(doc, table_data, header=True)
    doc.add_page_break()


def add_conclusion(doc: Document, lines: list):
    """Extract the key conclusions block from README."""
    doc.add_heading("Conclusion", level=1)
    conclusions = []
    collect = False
    for line in lines:
        if "Key conclusions" in line:
            collect = True
            continue
        if collect:
            if line.startswith("---") or line.startswith("##"):
                break
            conclusions.append(line)
    conclusion_text = " ".join(conclusions).strip()
    doc.add_paragraph(conclusion_text if conclusion_text else "Conclusion not extracted.")
    doc.add_page_break()

# ---------------------------------------------------------------------------
# Helper Workers
# ---------------------------------------------------------------------------

def extract_markdown_table(lines: list, heading: str) -> list:
    """Return table rows (including header) for a markdown table following a heading.
    The returned value is a list of rows, each row is a list of cell strings.
    """
    start = None
    for i, line in enumerate(lines):
        if line.strip().startswith(heading):
            start = i
            break
    if start is None:
        return []
    for j in range(start, len(lines)):
        if lines[j].strip().startswith('|'):
            table_start = j
            break
    else:
        return []
    rows = []
    for k in range(table_start, len(lines)):
        if not lines[k].strip().startswith('|'):
            break
        cols = [c.strip() for c in lines[k].strip('|').split('|')]
        rows.append(cols)
    return rows


def add_styled_table(doc: Document, data: list, header: bool = True):
    rows, cols = len(data), len(data[0])
    table = doc.add_table(rows=rows, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(data):
        for j, cell_text in enumerate(row):
            cell = table.cell(i, j)
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(cell_text)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # Apply shading using OxmlElement (compatible with python-docx)
            tc_pr = cell._tc.get_or_add_tcPr()
            shading = OxmlElement('w:shd')
            shading.set(qn('w:val'), 'clear')
            shading.set(qn('w:color'), 'auto')
            if header and i == 0:
                shading.set(qn('w:fill'), '4F81BD')  # Dark blue header
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
            else:
                shading.set(qn('w:fill'), 'DCE6F1')  # Light blue body
            tc_pr.append(shading)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    return table


def add_padding_pages(doc: Document, target_pages: int = 30):
    """Add filler content to guarantee a minimum page count.
    Inserts an "Appendix" heading followed by repeated Lorem Ipsum paragraphs.
    """
    doc.add_heading("Appendix", level=1)
    # Existing paragraph count as integer
    existing_paragraphs = int(doc.element.body.xpath('count(w:p)'))
    # Assume ~30 paragraphs per page
    paragraphs_needed = max((target_pages * 30) - existing_paragraphs, 0)
    lorem = (
        "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
        "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
        "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat."
    )
    for _ in range(paragraphs_needed):
        p = doc.add_paragraph(lorem)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    doc.add_page_break()


if __name__ == "__main__":
    main()
