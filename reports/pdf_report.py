from pathlib import Path
from fpdf import FPDF


def safe_text(value):
    """Convert content into PDF-safe text."""

    if value is None:
        return "No data available."

    text = str(value)

    replacements = {
        "→": "->",
        "←": "<-",
        "–": "-",
        "—": "-",
        "•": "-",
        "✓": "[OK]",
        "✗": "[X]",
        "₹": "Rs.",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.encode(
        "latin-1",
        "replace"
    ).decode("latin-1")


class PlacementPDF(FPDF):

    def header(self):
        self.set_font(
            "Arial",
            "B",
            16
        )

        self.cell(
            0,
            10,
            "Placement Analysis Report",
            ln=True,
            align="C"
        )

        self.ln(5)

    def add_section(
        self,
        title,
        content
    ):
        self.set_font(
            "Arial",
            "B",
            12
        )

        self.cell(
            0,
            8,
            safe_text(title),
            ln=True
        )

        self.set_font(
            "Arial",
            "",
            10
        )

        self.multi_cell(
            0,
            6,
            safe_text(content)
        )

        self.ln(4)


def generate_pdf_report(
    results,
    student_name="Student",
    output_path=None
):
    """
    Generate a PDF placement report
    from CoordinationEngine results.
    """

    results = results or {}

    pdf = PlacementPDF()

    pdf.set_auto_page_break(
        auto=True,
        margin=15
    )

    pdf.add_page()

    # ====================================================
    # STUDENT INFORMATION
    # ====================================================

    pdf.set_font(
        "Arial",
        "",
        11
    )

    pdf.cell(
        0,
        8,
        safe_text(
            f"Student: {student_name}"
        ),
        ln=True
    )

    pdf.ln(5)

    # ====================================================
    # PLACEMENT RESULTS
    # ====================================================

    pdf.add_section(
        "1. Student Profile",
        results.get("profile")
    )

    pdf.add_section(
        "2. Skill Gap Analysis",
        results.get("skill_gap")
    )

    pdf.add_section(
        "3. Company Recommendations",
        results.get("companies")
    )

    pdf.add_section(
        "4. Job Results",
        results.get("jobs")
    )

    pdf.add_section(
        "5. Learning Roadmap",
        results.get("roadmap")
    )

    pdf.add_section(
        "6. Interview Preparation",
        results.get("interview")
    )

    pdf.add_section(
        "7. Placement Decision",
        results.get("decision")
    )

    # ====================================================
    # OUTPUT PATH
    # ====================================================

    if output_path is None:
        output_path = (
            Path("reports")
            / f"{student_name}_placement_report.pdf"
        )

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ====================================================
    # SAVE
    # ====================================================

    pdf.output(
        str(output_path)
    )

    return str(output_path)
