import re
from io import BytesIO
from xml.sax.saxutils import escape

from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph as DocxParagraph
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.resume import CustomizedResumeContent, ExportFormat


def _resolve_contact_url(kind: str, raw_value: str) -> str | None:
    """Normalize a contact field value into a safe clickable URI."""
    value = raw_value.strip()
    if not value:
        return None

    if kind == "email":
        clean = value.removeprefix("mailto:").strip()
        return f"mailto:{clean}" if "@" in clean else None

    if kind == "phone":
        digits = re.sub(r"[^\d+]", "", value)
        return f"tel:{digits}" if digits else None

    if value.startswith(("https://", "http://")):
        return value

    if kind == "github" and "/" not in value and "." not in value:
        return f"https://github.com/{value.lstrip('@')}"

    if kind == "linkedin" and "/" not in value and "." not in value:
        return f"https://www.linkedin.com/in/{value.lstrip('@')}"

    return f"https://{value.lstrip('/')}"


def _format_header_parts(
    resume: CustomizedResumeContent,
) -> tuple[list[tuple[str, str, str | None]], list[tuple[str, str, str | None]]]:
    """Build left and right header entries as (label, display_value, url) tuples."""
    left: list[tuple[str, str, str | None]] = []
    right: list[tuple[str, str, str | None]] = []

    if resume.portfolio:
        left.append(
            ("Portfolio", resume.portfolio, _resolve_contact_url("portfolio", resume.portfolio))
        )
    if resume.github:
        left.append(("GitHub", resume.github, _resolve_contact_url("github", resume.github)))
    if resume.email:
        right.append(("Email", resume.email, _resolve_contact_url("email", resume.email)))
    if resume.phone:
        right.append(("Mobile", resume.phone, _resolve_contact_url("phone", resume.phone)))
    if resume.linkedin:
        right.append(
            ("LinkedIn", resume.linkedin, _resolve_contact_url("linkedin", resume.linkedin))
        )

    if not left and not right and resume.contact_info:
        left.append(("", resume.contact_info, None))

    return left, right


class ResumeExporterService:
    """Formats and exports a tailored resume into ATS-friendly PDF, DOCX, or TXT."""

    @staticmethod
    def render_plain_text(resume: CustomizedResumeContent) -> str:
        """Render structured resume fields into a clean ATS-friendly text document."""
        lines: list[str] = []

        if resume.full_name:
            lines.append(resume.full_name.upper())

        left_hdr, right_hdr = _format_header_parts(resume)
        header_meta = [
            f"{label}: {val}" if label else val for label, val, _ in [*right_hdr, *left_hdr]
        ]
        if header_meta:
            lines.append(" | ".join(header_meta))
        if lines:
            lines.append("")

        if resume.summary:
            lines.extend(["SUMMARY", "-" * 40, resume.summary.strip(), ""])

        if resume.skill_categories:
            lines.extend(["TECHNICAL SKILLS", "-" * 40])
            for group in resume.skill_categories:
                if group.items:
                    lines.append(f"  - {group.category}: {', '.join(group.items)}")
            lines.append("")
        elif resume.skills:
            lines.extend(["TECHNICAL SKILLS", "-" * 40, ", ".join(resume.skills), ""])

        if resume.experience:
            lines.extend(["EXPERIENCE", "-" * 40])
            for item in resume.experience:
                company_line = " | ".join(part for part in [item.company, item.location] if part)
                role_line = " | ".join(part for part in [item.role, item.duration] if part)
                if company_line:
                    lines.append(company_line)
                if role_line:
                    lines.append(role_line)
                for bullet in item.bullets:
                    lines.append(f"  - {bullet}")
                lines.append("")

        if resume.projects:
            lines.extend(["PROJECTS", "-" * 40])
            for project in resume.projects:
                title = project.name
                if project.technologies:
                    title = f"{title} ({', '.join(project.technologies)})"
                if project.description:
                    lines.append(f"  - {title}: {project.description}")
                else:
                    lines.append(f"  - {title}")
                for bullet in project.bullets:
                    lines.append(f"    * {bullet}")
            lines.append("")

        if resume.education:
            lines.extend(["EDUCATION", "-" * 40])
            for edu in resume.education:
                inst_line = " | ".join(part for part in [edu.institution, edu.location] if part)
                deg_line = " | ".join(part for part in [edu.degree, edu.year] if part)
                if inst_line:
                    lines.append(inst_line)
                if deg_line:
                    lines.append(deg_line)
                if edu.details:
                    lines.append(f"  {edu.details}")
            lines.append("")

        if resume.certifications:
            lines.extend(["CERTIFICATIONS", "-" * 40])
            for cert in resume.certifications:
                lines.append(f"  - {cert}")
            lines.append("")

        if resume.honors_and_awards:
            lines.extend(["HONORS AND AWARDS", "-" * 40])
            for award in resume.honors_and_awards:
                lines.append(f"  - {award}")
            lines.append("")

        if resume.volunteer_experience:
            lines.extend(["VOLUNTEER EXPERIENCE", "-" * 40])
            for vol in resume.volunteer_experience:
                lines.append(f"  - {vol}")
            lines.append("")

        return "\n".join(lines).strip()

    def export(
        self,
        *,
        resume: CustomizedResumeContent,
        fmt: ExportFormat,
        filename: str = "tailored_resume",
    ) -> tuple[bytes, str, str]:
        """Export the customized resume to the requested file format."""
        safe_stem = self._sanitize_filename(filename)

        if fmt == "txt":
            text_body = resume.plain_text.strip() or self.render_plain_text(resume)
            return text_body.encode("utf-8"), "text/plain; charset=utf-8", f"{safe_stem}.txt"

        if fmt == "docx":
            return (
                self._to_docx(resume),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                f"{safe_stem}.docx",
            )

        return self._to_pdf(resume), "application/pdf", f"{safe_stem}.pdf"

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        stem = re.sub(r"[^A-Za-z0-9._-]+", "_", filename.strip()).strip("._-")
        return stem or "tailored_resume"

    @staticmethod
    def _add_docx_section_heading(doc: DocxDocument, title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(title.upper())
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

        p_pr = p._p.get_or_add_pPr()
        p_bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "1E293B")
        p_bdr.append(bottom)
        p_pr.append(p_bdr)

    @staticmethod
    def _set_docx_table_borderless(table: object) -> None:
        tbl_pr = table._tbl.tblPr  # type: ignore[attr-defined]
        borders = OxmlElement("w:tblBorders")
        for border_name in ("top", "left", "bottom", "right", "insideH", "insideV"):
            border = OxmlElement(f"w:{border_name}")
            border.set(qn("w:val"), "none")
            borders.append(border)
        tbl_pr.append(borders)

    @staticmethod
    def _add_docx_two_col_line(
        doc: DocxDocument,
        *,
        left_text: str,
        right_text: str,
        right_edge_inches: float,
        bold: bool = False,
        italic: bool = False,
        font_size: float = 9.0,
        space_before: float = 0.0,
        space_after: float = 0.5,
    ) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.tab_stops.add_tab_stop(Inches(right_edge_inches), WD_TAB_ALIGNMENT.RIGHT)
        left_run = p.add_run(left_text)
        left_run.bold = bold
        left_run.italic = italic
        left_run.font.size = Pt(font_size)
        if right_text:
            tab_run = p.add_run(f"\t{right_text}")
            tab_run.italic = italic
            tab_run.font.size = Pt(font_size - 0.5 if bold else font_size)

    @staticmethod
    def _add_docx_bullet(
        doc: DocxDocument,
        *,
        text: str = "",
        bold_prefix: str = "",
        indent_inches: float = 0.16,
        font_size: float = 8.8,
        bullet_char: str = "•",
    ) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(indent_inches)
        p.paragraph_format.first_line_indent = Inches(-0.12)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.04

        marker = p.add_run(f"{bullet_char} ")
        marker.font.size = Pt(font_size)

        if bold_prefix:
            b_run = p.add_run(bold_prefix)
            b_run.bold = True
            b_run.font.size = Pt(font_size)
        if text:
            t_run = p.add_run(text)
            t_run.font.size = Pt(font_size)

    @staticmethod
    def _add_docx_hyperlink(
        paragraph: DocxParagraph,
        *,
        text: str,
        url: str,
        font_size: float = 8.5,
    ) -> None:
        r_id = paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)

        new_run = OxmlElement("w:r")
        r_pr = OxmlElement("w:rPr")

        color = OxmlElement("w:color")
        color.set(qn("w:val"), "1D4ED8")
        r_pr.append(color)

        underline = OxmlElement("w:u")
        underline.set(qn("w:val"), "single")
        r_pr.append(underline)

        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), str(int(font_size * 2)))
        r_pr.append(sz)

        new_run.append(r_pr)
        t_el = OxmlElement("w:t")
        t_el.text = text
        new_run.append(t_el)
        hyperlink.append(new_run)
        paragraph._p.append(hyperlink)

    @classmethod
    def _write_docx_header_line(
        cls,
        paragraph: DocxParagraph,
        *,
        label: str,
        value: str,
        url: str | None,
        font_size: float = 8.5,
    ) -> None:
        if label:
            lbl_run = paragraph.add_run(f"{label}: ")
            lbl_run.font.size = Pt(font_size)
        if url:
            cls._add_docx_hyperlink(paragraph, text=value, url=url, font_size=font_size)
        else:
            val_run = paragraph.add_run(value)
            val_run.font.size = Pt(font_size)

    @classmethod
    def _to_docx(cls, resume: CustomizedResumeContent) -> bytes:
        doc = Document()
        margin_lr = 0.45
        margin_tb = 0.36
        usable_width = 8.5 - (2 * margin_lr)

        for section in doc.sections:
            section.page_width = Inches(8.5)
            section.page_height = Inches(11.0)
            section.top_margin = Inches(margin_tb)
            section.bottom_margin = Inches(margin_tb)
            section.left_margin = Inches(margin_lr)
            section.right_margin = Inches(margin_lr)

        normal_style = doc.styles["Normal"]
        normal_style.font.name = "Calibri"
        normal_style.font.size = Pt(9)
        normal_style.paragraph_format.space_before = Pt(0)
        normal_style.paragraph_format.space_after = Pt(1)
        normal_style.paragraph_format.line_spacing = 1.05

        left_hdr, right_hdr = _format_header_parts(resume)
        if resume.full_name or left_hdr or right_hdr:
            hdr_table = doc.add_table(rows=1, cols=2)
            hdr_table.autofit = False
            cls._set_docx_table_borderless(hdr_table)
            hdr_table.columns[0].width = Inches(usable_width * 0.56)
            hdr_table.columns[1].width = Inches(usable_width * 0.44)

            left_cell = hdr_table.rows[0].cells[0]
            right_cell = hdr_table.rows[0].cells[1]

            left_p = left_cell.paragraphs[0]
            left_p.paragraph_format.space_after = Pt(0)
            left_p.paragraph_format.line_spacing = 1.05
            if resume.full_name:
                name_run = left_p.add_run(resume.full_name)
                name_run.bold = True
                name_run.font.size = Pt(15)
            for label, value, url in left_hdr:
                lp = left_cell.add_paragraph()
                lp.paragraph_format.space_after = Pt(0)
                lp.paragraph_format.line_spacing = 1.05
                cls._write_docx_header_line(lp, label=label, value=value, url=url)

            right_p = right_cell.paragraphs[0]
            right_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            right_p.paragraph_format.space_after = Pt(0)
            right_p.paragraph_format.line_spacing = 1.05
            if right_hdr:
                lbl0, val0, url0 = right_hdr[0]
                cls._write_docx_header_line(right_p, label=lbl0, value=val0, url=url0)
                for label, value, url in right_hdr[1:]:
                    rp = right_cell.add_paragraph()
                    rp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    rp.paragraph_format.space_after = Pt(0)
                    rp.paragraph_format.line_spacing = 1.05
                    cls._write_docx_header_line(rp, label=label, value=value, url=url)

        if resume.summary:
            cls._add_docx_section_heading(doc, "Summary")
            sp = doc.add_paragraph(resume.summary)
            sp.paragraph_format.space_after = Pt(1.5)
            for r in sp.runs:
                r.font.size = Pt(8.8)

        if resume.skill_categories or resume.skills:
            cls._add_docx_section_heading(doc, "Technical Skills")
            if resume.skill_categories:
                for group in resume.skill_categories:
                    if not group.items:
                        continue
                    cls._add_docx_bullet(
                        doc,
                        bold_prefix=f"{group.category}: ",
                        text=", ".join(group.items),
                    )
            else:
                sk = doc.add_paragraph(", ".join(resume.skills))
                for r in sk.runs:
                    r.font.size = Pt(8.8)

        if resume.experience:
            cls._add_docx_section_heading(doc, "Experience")
            for item in resume.experience:
                cls._add_docx_two_col_line(
                    doc,
                    left_text=item.company or item.role,
                    right_text=item.location,
                    right_edge_inches=usable_width,
                    bold=True,
                    font_size=9.2,
                    space_before=1.5,
                    space_after=0,
                )
                role_text = item.role if item.company else ""
                if role_text or item.duration:
                    cls._add_docx_two_col_line(
                        doc,
                        left_text=role_text,
                        right_text=item.duration,
                        right_edge_inches=usable_width,
                        italic=True,
                        font_size=8.8,
                        space_after=1,
                    )
                for bullet in item.bullets:
                    cls._add_docx_bullet(doc, text=bullet)

        if resume.projects:
            cls._add_docx_section_heading(doc, "Projects")
            for project in resume.projects:
                title = project.name
                if project.technologies:
                    title = f"{title} ({', '.join(project.technologies)})"
                cls._add_docx_bullet(
                    doc,
                    bold_prefix=f"{title}: " if project.description else title,
                    text=project.description,
                )
                for bullet in project.bullets:
                    cls._add_docx_bullet(
                        doc,
                        text=bullet,
                        indent_inches=0.30,
                        bullet_char="◦",
                    )

        if resume.education:
            cls._add_docx_section_heading(doc, "Education")
            for edu in resume.education:
                cls._add_docx_two_col_line(
                    doc,
                    left_text=edu.institution,
                    right_text=edu.location,
                    right_edge_inches=usable_width,
                    bold=True,
                    font_size=9.0,
                    space_before=1,
                    space_after=0,
                )
                cls._add_docx_two_col_line(
                    doc,
                    left_text=edu.degree,
                    right_text=edu.year,
                    right_edge_inches=usable_width,
                    italic=True,
                    font_size=8.6,
                    space_after=1,
                )
                if edu.details:
                    dp = doc.add_paragraph(edu.details)
                    dp.paragraph_format.space_after = Pt(1)
                    for r in dp.runs:
                        r.font.size = Pt(8.5)

        if resume.certifications:
            cls._add_docx_section_heading(doc, "Certifications")
            for cert in resume.certifications:
                cls._add_docx_bullet(doc, text=cert)

        if resume.honors_and_awards:
            cls._add_docx_section_heading(doc, "Honors and Awards")
            for award in resume.honors_and_awards:
                cls._add_docx_bullet(doc, text=award)

        if resume.volunteer_experience:
            cls._add_docx_section_heading(doc, "Volunteer Experience")
            for vol in resume.volunteer_experience:
                cls._add_docx_bullet(doc, text=vol)

        buffer = BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _to_pdf(resume: CustomizedResumeContent) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            leftMargin=0.55 * inch,
            rightMargin=0.55 * inch,
            topMargin=0.48 * inch,
            bottomMargin=0.48 * inch,
            title=resume.full_name or "Tailored Resume",
        )
        usable_width = LETTER[0] - (1.1 * inch)

        styles = getSampleStyleSheet()
        name_style = ParagraphStyle(
            "ResumeName",
            parent=styles["Heading1"],
            fontName="Times-Bold",
            fontSize=17,
            leading=20,
            spaceAfter=2,
            textColor=colors.HexColor("#0f172a"),
        )
        header_left_style = ParagraphStyle(
            "HeaderLeft",
            parent=styles["Normal"],
            fontName="Times-Roman",
            fontSize=9,
            leading=11.5,
            textColor=colors.HexColor("#1e293b"),
        )
        header_right_style = ParagraphStyle(
            "HeaderRight",
            parent=header_left_style,
            alignment=2,  # RIGHT
        )
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontName="Times-Bold",
            fontSize=10.5,
            leading=13,
            spaceBefore=7,
            spaceAfter=1,
            textColor=colors.HexColor("#0f172a"),
        )
        body_style = ParagraphStyle(
            "ResumeBody",
            parent=styles["Normal"],
            fontName="Times-Roman",
            fontSize=9.5,
            leading=12.5,
            spaceAfter=2.5,
            textColor=colors.HexColor("#0f172a"),
        )
        body_right_style = ParagraphStyle(
            "ResumeBodyRight",
            parent=body_style,
            alignment=2,
        )
        bullet_style = ParagraphStyle(
            "ResumeBullet",
            parent=body_style,
            leftIndent=12,
            firstLineIndent=-8,
            spaceAfter=1.8,
        )

        def add_section_header(title: str) -> None:
            story.append(Paragraph(escape(title.upper()), section_style))
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.75,
                    color=colors.HexColor("#1e293b"),
                    spaceBefore=0,
                    spaceAfter=4,
                )
            )

        def two_col_row(left_html: str, right_html: str) -> Table:
            tbl = Table(
                [[Paragraph(left_html, body_style), Paragraph(right_html, body_right_style)]],
                colWidths=[usable_width * 0.65, usable_width * 0.35],
            )
            tbl.setStyle(
                TableStyle(
                    [
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            return tbl

        story: list[Flowable] = []

        def format_pdf_header_item(label: str, value: str, url: str | None) -> str:
            val_html = escape(value)
            if url:
                val_html = f'<a href="{escape(url)}" color="#1d4ed8">{val_html}</a>'
            return f"{escape(label)}: {val_html}" if label else val_html

        left_hdr, right_hdr = _format_header_parts(resume)
        left_cell_items: list[Paragraph] = []
        if resume.full_name:
            left_cell_items.append(Paragraph(escape(resume.full_name), name_style))
        for label, value, url in left_hdr:
            left_cell_items.append(
                Paragraph(format_pdf_header_item(label, value, url), header_left_style)
            )

        right_cell_items = [
            Paragraph(format_pdf_header_item(label, value, url), header_right_style)
            for label, value, url in right_hdr
        ]

        if left_cell_items or right_cell_items:
            header_table = Table(
                [
                    [
                        left_cell_items or [Paragraph("", header_left_style)],
                        right_cell_items or [Paragraph("", header_right_style)],
                    ]
                ],
                colWidths=[usable_width * 0.56, usable_width * 0.44],
            )
            header_table.setStyle(
                TableStyle(
                    [
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            story.append(header_table)

        if resume.summary:
            add_section_header("Summary")
            story.append(Paragraph(escape(resume.summary), body_style))

        if resume.skill_categories or resume.skills:
            add_section_header("Technical Skills")
            if resume.skill_categories:
                for group in resume.skill_categories:
                    if not group.items:
                        continue
                    items_text = escape(", ".join(group.items))
                    story.append(
                        Paragraph(
                            f"&bull; <b>{escape(group.category)}:</b> {items_text}",
                            bullet_style,
                        )
                    )
            else:
                story.append(Paragraph(escape(", ".join(resume.skills)), body_style))

        if resume.experience:
            add_section_header("Experience")
            for item in resume.experience:
                story.append(
                    two_col_row(
                        f"<b>{escape(item.company or item.role)}</b>",
                        escape(item.location),
                    )
                )
                role_html = f"<i>{escape(item.role)}</i>" if item.company else ""
                dur_html = f"<i>{escape(item.duration)}</i>" if item.duration else ""
                if role_html or dur_html:
                    story.append(two_col_row(role_html, dur_html))
                for bullet in item.bullets:
                    story.append(Paragraph(f"&bull; {escape(bullet)}", bullet_style))
                story.append(Spacer(1, 3))

        if resume.projects:
            add_section_header("Projects")
            for project in resume.projects:
                title_html = f"<b>{escape(project.name)}</b>"
                if project.technologies:
                    title_html += f" <b>({escape(', '.join(project.technologies))})</b>"
                if project.description:
                    story.append(
                        Paragraph(
                            f"&bull; {title_html}: {escape(project.description)}",
                            bullet_style,
                        )
                    )
                else:
                    story.append(Paragraph(f"&bull; {title_html}", bullet_style))
                for bullet in project.bullets:
                    story.append(Paragraph(f"&ndash; {escape(bullet)}", bullet_style))

        if resume.education:
            add_section_header("Education")
            for edu in resume.education:
                story.append(two_col_row(f"<b>{escape(edu.institution)}</b>", escape(edu.location)))
                deg_html = f"<i>{escape(edu.degree)}</i>"
                year_html = f"<i>{escape(edu.year)}</i>" if edu.year else ""
                story.append(two_col_row(deg_html, year_html))
                if edu.details:
                    story.append(Paragraph(escape(edu.details), body_style))

        if resume.certifications:
            add_section_header("Certifications")
            for cert in resume.certifications:
                story.append(Paragraph(f"&bull; {escape(cert)}", bullet_style))

        if resume.honors_and_awards:
            add_section_header("Honors and Awards")
            for award in resume.honors_and_awards:
                story.append(Paragraph(f"&bull; {escape(award)}", bullet_style))

        if resume.volunteer_experience:
            add_section_header("Volunteer Experience")
            for vol in resume.volunteer_experience:
                story.append(Paragraph(f"&bull; {escape(vol)}", bullet_style))

        doc.build(story)
        return buffer.getvalue()
