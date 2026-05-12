from pathlib import Path


def export_txt(payload, path):
    """Write the generated study pack as a plain text file."""
    path = Path(path)
    lines = _plain_lines(payload)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def export_pdf(payload, path):
    """Write the generated study pack as PDF, preferring ReportLab when available."""
    path = Path(path)
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    except ImportError:
        return _export_pdf_with_fpdf(payload, path)

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=letter, title=payload.get("title", "Study Notes"))
    story = []
    for line in _plain_lines(payload):
        style = styles["Heading2"] if line and not line.startswith("-") and line.endswith(":") else styles["BodyText"]
        story.append(Paragraph(_escape(line), style))
        story.append(Spacer(1, 6))
    doc.build(story)
    return path


def _export_pdf_with_fpdf(payload, path):
    """PDF fallback for environments where ReportLab is not installed."""
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise RuntimeError("Install reportlab or fpdf to export PDF notes.") from exc

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    width = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_font("Arial", "B", 16)
    pdf.multi_cell(width, 10, _latin(payload.get("title", "Study Notes")))
    pdf.ln(2)
    pdf.set_font("Arial", "", 10)
    for line in _plain_lines(payload)[2:]:
        if line.endswith(":"):
            pdf.set_font("Arial", "B", 12)
            pdf.multi_cell(width, 8, _latin(line))
            pdf.set_font("Arial", "", 10)
        else:
            pdf.multi_cell(width, 6, _latin(line))
    pdf.output(str(path))
    return path


def _plain_lines(payload):
    """Flatten the API payload into ordered lines shared by TXT and PDF exports."""
    notes = payload.get("notes", {})
    summary = payload.get("summary", {})
    lines = [
        payload.get("title", "Study Notes"),
        "",
        "Summary:",
        summary.get("detailed", ""),
        "",
        "Key Points:",
    ]
    lines.extend(f"- {point}" for point in payload.get("key_points", []))
    lines.extend(["", "Structured Notes:", notes.get("overview", "")])
    for section in ("main_concepts", "important_definitions", "examples"):
        lines.append("")
        lines.append(section.replace("_", " ").title() + ":")
        lines.extend(f"- {item}" for item in notes.get(section, []))
    lines.extend(["", "Quiz Questions:"])
    for idx, item in enumerate(payload.get("quiz", []), start=1):
        lines.append(f"{idx}. {item['question']}")
        lines.append(f"Answer: {item['answer']}")
    return lines


def _escape(value):
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _latin(value):
    return str(value).encode("latin-1", "replace").decode("latin-1")
