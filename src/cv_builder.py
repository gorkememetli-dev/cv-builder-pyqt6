import json
import os
import tempfile
from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QTextEdit, QPushButton, QFileDialog, QMessageBox,
    QListWidget, QListWidgetItem, QDialog, QDialogButtonBox, QComboBox,
    QCheckBox, QFormLayout, QGroupBox, QSplitter
)

# ------------------------------
# Data Model
# ------------------------------
@dataclass
class LinkItem:
    platform: str
    url: str

@dataclass
class ExperienceItem:
    company: str
    title: str
    start_month: int
    start_year: int
    end_month: Optional[int] = None
    end_year: Optional[int] = None
    ongoing: bool = False
    details: str = ""  # multiline lines -> bullets

@dataclass
class EducationItem:
    school: str
    program: str
    start_month: int
    start_year: int
    end_month: Optional[int] = None
    end_year: Optional[int] = None
    ongoing: bool = False
    details: str = ""

@dataclass
class CVProfile:
    full_name: str = ""
    headline: str = ""
    location: str = ""
    phone: str = ""
    email: str = ""
    summary: str = ""
    skills: str = ""
    photo_path: str = ""
    links: List[LinkItem] = field(default_factory=list)
    experiences: List[ExperienceItem] = field(default_factory=list)
    education: List[EducationItem] = field(default_factory=list)

# ------------------------------
# Helpers
# ------------------------------
MONTHS_TR = [
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
]

def fmt_my(month: int, year: int) -> str:
    return f"{MONTHS_TR[month-1]} {year}"

def fmt_range(start_m, start_y, end_m, end_y, ongoing: bool) -> str:
    start = fmt_my(start_m, start_y)
    if ongoing:
        return f"{start} – Devam"
    if end_m and end_y:
        return f"{start} – {fmt_my(end_m, end_y)}"
    return f"{start} – (Belirtilmedi)"

def lines_to_bullets(text: str) -> List[str]:
    bullets = []
    for ln in (text or "").splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("-"):
            s = s.lstrip("-").strip()
        bullets.append(s)
    return bullets

# ------------------------------
# Month-Year Picker Widgets
# ------------------------------
class MonthYearPicker(QWidget):
    def __init__(self, parent=None, year_from=1990, year_to=None):
        super().__init__(parent)
        if year_to is None:
            year_to = datetime.now().year + 5

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.cmb_month = QComboBox()
        self.cmb_month.addItems(MONTHS_TR)

        self.cmb_year = QComboBox()
        self.cmb_year.addItems([str(y) for y in range(year_from, year_to + 1)])

        layout.addWidget(self.cmb_month)
        layout.addWidget(self.cmb_year)

    def set_value(self, month: int, year: int):
        self.cmb_month.setCurrentIndex(max(0, month - 1))
        idx = self.cmb_year.findText(str(year))
        if idx >= 0:
            self.cmb_year.setCurrentIndex(idx)

    def value(self):
        month = self.cmb_month.currentIndex() + 1
        year = int(self.cmb_year.currentText())
        return month, year

class MonthYearRange(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.start = MonthYearPicker()
        self.end = MonthYearPicker()
        self.chk_ongoing = QCheckBox("Devam ediyor")

        layout.addWidget(QLabel("Başlangıç:"), 0, 0)
        layout.addWidget(self.start, 0, 1)
        layout.addWidget(QLabel("Bitiş:"), 1, 0)
        layout.addWidget(self.end, 1, 1)
        layout.addWidget(self.chk_ongoing, 2, 1)

        self.chk_ongoing.toggled.connect(self.end.setDisabled)

    def set_values(self, sm, sy, em, ey, ongoing):
        self.start.set_value(sm, sy)
        if em and ey:
            self.end.set_value(em, ey)
        self.chk_ongoing.setChecked(bool(ongoing))
        self.end.setDisabled(bool(ongoing))

    def values(self):
        sm, sy = self.start.value()
        ongoing = self.chk_ongoing.isChecked()
        if ongoing:
            return sm, sy, None, None, True
        em, ey = self.end.value()
        return sm, sy, em, ey, False

# ------------------------------
# Dialogs
# ------------------------------
class LinkDialog(QDialog):
    def __init__(self, parent=None, item: Optional[LinkItem] = None):
        super().__init__(parent)
        self.setWindowTitle("Link Ekle / Düzenle")
        layout = QFormLayout(self)

        self.cmb_platform = QComboBox()
        self.cmb_platform.addItems(["LinkedIn", "GitHub", "GrabCAD", "Website", "Behance", "Diğer"])
        self.edt_url = QLineEdit()

        layout.addRow("Platform:", self.cmb_platform)
        layout.addRow("URL:", self.edt_url)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addRow(btns)

        if item:
            idx = self.cmb_platform.findText(item.platform)
            if idx >= 0:
                self.cmb_platform.setCurrentIndex(idx)
            self.edt_url.setText(item.url)

    def get_item(self) -> LinkItem:
        return LinkItem(
            platform=self.cmb_platform.currentText().strip(),
            url=self.edt_url.text().strip()
        )

class ExperienceDialog(QDialog):
    def __init__(self, parent=None, item: Optional[ExperienceItem] = None):
        super().__init__(parent)
        self.setWindowTitle("Deneyim Ekle / Düzenle")
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.edt_company = QLineEdit()
        self.edt_title = QLineEdit()
        self.range = MonthYearRange()
        self.txt_details = QTextEdit()
        self.txt_details.setPlaceholderText("- Satır satır yaz. Her satır madde olur.")

        form.addRow("Şirket:", self.edt_company)
        form.addRow("Ünvan:", self.edt_title)
        form.addRow("Tarih Aralığı:", self.range)
        form.addRow("Yapılanlar (satır satır):", self.txt_details)

        layout.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        if item:
            self.edt_company.setText(item.company)
            self.edt_title.setText(item.title)
            self.range.set_values(item.start_month, item.start_year, item.end_month, item.end_year, item.ongoing)
            self.txt_details.setPlainText(item.details)

    def get_item(self) -> ExperienceItem:
        sm, sy, em, ey, ongoing = self.range.values()
        return ExperienceItem(
            company=self.edt_company.text().strip(),
            title=self.edt_title.text().strip(),
            start_month=sm,
            start_year=sy,
            end_month=em,
            end_year=ey,
            ongoing=ongoing,
            details=self.txt_details.toPlainText().strip()
        )

class EducationDialog(QDialog):
    def __init__(self, parent=None, item: Optional[EducationItem] = None):
        super().__init__(parent)
        self.setWindowTitle("Eğitim Ekle / Düzenle")
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.edt_school = QLineEdit()
        self.edt_program = QLineEdit()
        self.range = MonthYearRange()
        self.txt_details = QTextEdit()

        form.addRow("Okul:", self.edt_school)
        form.addRow("Bölüm/Program:", self.edt_program)
        form.addRow("Tarih Aralığı:", self.range)
        form.addRow("Detaylar:", self.txt_details)

        layout.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        if item:
            self.edt_school.setText(item.school)
            self.edt_program.setText(item.program)
            self.range.set_values(item.start_month, item.start_year, item.end_month, item.end_year, item.ongoing)
            self.txt_details.setPlainText(item.details)

    def get_item(self) -> EducationItem:
        sm, sy, em, ey, ongoing = self.range.values()
        return EducationItem(
            school=self.edt_school.text().strip(),
            program=self.edt_program.text().strip(),
            start_month=sm,
            start_year=sy,
            end_month=em,
            end_year=ey,
            ongoing=ongoing,
            details=self.txt_details.toPlainText().strip()
        )

# ------------------------------
# Exporters (DOCX / PDF)
# ------------------------------
def export_to_docx(profile: CVProfile, out_path: str):
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    section = doc.sections[0]
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)

    table = doc.add_table(rows=1, cols=2)
    table.autofit = True
    left = table.cell(0, 0)
    right = table.cell(0, 1)

    if profile.photo_path and os.path.exists(profile.photo_path):
        try:
            p = left.paragraphs[0]
            run = p.add_run()
            run.add_picture(profile.photo_path, width=Inches(1.2))
        except Exception:
            left.text = ""

    p_name = right.paragraphs[0]
    run = p_name.add_run(profile.full_name.strip() or "Ad Soyad")
    run.bold = True
    run.font.size = Pt(16)

    if profile.headline.strip():
        p_head = right.add_paragraph(profile.headline.strip())
        p_head.runs[0].font.size = Pt(11)

    contact_line = " • ".join([x for x in [profile.location, profile.phone, profile.email] if (x or "").strip()])
    if contact_line:
        p_c = right.add_paragraph(contact_line)
        p_c.runs[0].font.size = Pt(10)

    if profile.links:
        links_line = " | ".join([f"{l.platform}: {l.url}" for l in profile.links if l.url.strip()])
        if links_line:
            p_l = right.add_paragraph(links_line)
            p_l.runs[0].font.size = Pt(9)

    doc.add_paragraph("")

    def add_heading(text):
        h = doc.add_paragraph(text)
        h.runs[0].bold = True
        h.runs[0].font.size = Pt(12)

    def add_bullets(text):
        for b in lines_to_bullets(text):
            doc.add_paragraph(b, style="List Bullet")

    if profile.summary.strip():
        add_heading("Özet")
        doc.add_paragraph(profile.summary.strip())

    if profile.skills.strip():
        add_heading("Yetkinlikler")
        add_bullets(profile.skills)

    if profile.experiences:
        add_heading("İş Deneyimi")
        for exp in profile.experiences:
            line = f"{exp.title} — {exp.company}"
            p = doc.add_paragraph()
            r = p.add_run(line)
            r.bold = True

            d = fmt_range(exp.start_month, exp.start_year, exp.end_month, exp.end_year, exp.ongoing)
            p2 = doc.add_paragraph(d)
            p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p2.runs[0].font.size = Pt(9)

            if exp.details.strip():
                add_bullets(exp.details)

    if profile.education:
        add_heading("Eğitim")
        for edu in profile.education:
            line = f"{edu.school} — {edu.program}"
            p = doc.add_paragraph()
            r = p.add_run(line)
            r.bold = True

            d = fmt_range(edu.start_month, edu.start_year, edu.end_month, edu.end_year, edu.ongoing)
            p2 = doc.add_paragraph(d)
            p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p2.runs[0].font.size = Pt(9)

            if edu.details.strip():
                add_bullets(edu.details)

    doc.save(out_path)

def export_to_pdf(profile: CVProfile, out_path: str):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        Image as RLImage, Table, TableStyle,
        ListFlowable, ListItem
    )
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # --------- Türkçe için font embed ----------
    font_candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\calibri.ttf",
        os.path.join(os.getcwd(), "assets", "fonts", "DejaVuSans.ttf"),
        os.path.join(os.path.dirname(__file__), "assets", "fonts", "DejaVuSans.ttf"),
    ]

    font_ok = False
    last_err = None

    for p in font_candidates:
        if not os.path.exists(p):
            continue
        try:
            pdfmetrics.registerFont(TTFont("CVFont", p))
            font_ok = True
            break
        except Exception as e:
            last_err = e
            continue

    if not font_ok:
        raise RuntimeError(
            "PDF font yüklenemedi. Denenen fontlar:\n"
            + "\n".join(font_candidates)
            + f"\n\nSon hata: {type(last_err).__name__}: {last_err}"
        )

    # --------- Styles (satır aralığı/boşluk düzelt) ----------
    base = getSampleStyleSheet()
    normal = ParagraphStyle(
        "CVNormal",
        parent=base["Normal"],
        fontName="CVFont",
        fontSize=10.5,
        leading=13.5,
        spaceAfter=2
    )
    name_style = ParagraphStyle(
        "CVName",
        parent=normal,
        fontSize=16,
        leading=20,
        spaceAfter=4
    )
    headline_style = ParagraphStyle(
        "CVHeadline",
        parent=normal,
        fontSize=11,
        leading=14,
        spaceAfter=6
    )
    small_style = ParagraphStyle(
        "CVSmall",
        parent=normal,
        fontSize=9,
        leading=12,
        spaceAfter=3
    )
    heading_style = ParagraphStyle(
        "CVHeading",
        parent=normal,
        fontSize=12,
        leading=16,
        spaceBefore=6,
        spaceAfter=4
    )

    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.6 * cm,
        bottomMargin=1.6 * cm
    )

    story = []

    # --------- WEBP vb. güvenli resim hazırlama ----------
    def _prepare_image_for_reportlab(path: str):
        ext = os.path.splitext(path)[1].lower()
        if ext in [".png", ".jpg", ".jpeg"]:
            return path, None

        try:
            from PIL import Image
        except Exception:
            return path, None

        try:
            im = Image.open(path)
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
            tmp.close()
            im.convert("RGBA").save(tmp.name, "PNG")
            return tmp.name, tmp.name
        except Exception:
            return path, None

    # --------- Header: photo + info ----------
    img = None
    temp_img = None

    if profile.photo_path and os.path.exists(profile.photo_path):
        usable_path, temp_img = _prepare_image_for_reportlab(profile.photo_path)
        try:
            img = RLImage(usable_path)
            # oran koruyarak 3x3 cm kutuya sığdır
            target_w, target_h = 3.0 * cm, 3.0 * cm
            iw, ih = img.imageWidth, img.imageHeight
            scale = min(target_w / iw, target_h / ih)
            img.drawWidth = iw * scale
            img.drawHeight = ih * scale
        except Exception:
            img = None

    name = Paragraph(f"<b>{profile.full_name or 'Ad Soyad'}</b>", name_style)
    head = Paragraph(profile.headline or "", headline_style)

    contact = " • ".join([x for x in [profile.location, profile.phone, profile.email] if (x or "").strip()])
    contact_p = Paragraph(contact, small_style) if contact else Paragraph("", small_style)

    links_line = ""
    if profile.links:
        links_line = " | ".join([f"{l.platform}: {l.url}" for l in profile.links if l.url.strip()])
    links_p = Paragraph(links_line, small_style) if links_line else Paragraph("", small_style)

    right_col = [
        [name],
        [head],
        [contact_p],
        [links_p],
    ]
    right_table = Table(right_col, colWidths=[14.5 * cm])
    right_table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))

    if img:
        header = Table([[img, right_table]], colWidths=[3.2 * cm, 14.3 * cm])
        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
    else:
        header = Table([[right_table]], colWidths=[17.5 * cm])
        header.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))

    story.append(header)
    story.append(Spacer(1, 10))

    def heading(txt):
        story.append(Paragraph(f"<b>{txt}</b>", heading_style))

    def bullets(text):
        items = [ListItem(Paragraph(b, normal)) for b in lines_to_bullets(text)]
        if items:
            story.append(ListFlowable(items, bulletType="bullet", leftIndent=14))

    if (profile.summary or "").strip():
        heading("Özet")
        story.append(Paragraph(profile.summary.strip(), normal))
        story.append(Spacer(1, 8))

    if (profile.skills or "").strip():
        heading("Yetkinlikler")
        bullets(profile.skills)
        story.append(Spacer(1, 8))

    if profile.experiences:
        heading("İş Deneyimi")
        for exp in profile.experiences:
            story.append(Paragraph(f"<b>{exp.title} — {exp.company}</b>", normal))
            story.append(Paragraph(fmt_range(exp.start_month, exp.start_year, exp.end_month, exp.end_year, exp.ongoing), small_style))
            bullets(exp.details)
            story.append(Spacer(1, 8))

    if profile.education:
        heading("Eğitim")
        for edu in profile.education:
            story.append(Paragraph(f"<b>{edu.school} — {edu.program}</b>", normal))
            story.append(Paragraph(fmt_range(edu.start_month, edu.start_year, edu.end_month, edu.end_year, edu.ongoing), small_style))
            bullets(edu.details)
            story.append(Spacer(1, 8))

    try:
        doc.build(story)
    finally:
        if temp_img and os.path.exists(temp_img):
            try:
                os.remove(temp_img)
            except Exception:
                pass

# ------------------------------
# Main Window
# ------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CV Builder (Word/PDF Export)")
        self.profile = CVProfile()
        self.current_json_path = ""

        root = QWidget()
        self.setCentralWidget(root)
        main = QVBoxLayout(root)

        # Top actions
        act = QHBoxLayout()
        self.btn_new = QPushButton("Yeni")
        self.btn_open = QPushButton("Aç (JSON)")
        self.btn_save = QPushButton("Kaydet")
        self.btn_saveas = QPushButton("Farklı Kaydet")
        self.btn_docx = QPushButton("Word'e Aktar (.docx)")
        self.btn_pdf = QPushButton("PDF'e Aktar (.pdf)")
        for b in [self.btn_new, self.btn_open, self.btn_save, self.btn_saveas, self.btn_docx, self.btn_pdf]:
            act.addWidget(b)
        act.addStretch(1)
        main.addLayout(act)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        main.addWidget(splitter, 1)

        # Left
        left = QWidget()
        lytL = QVBoxLayout(left)

        g_personal = QGroupBox("Kişisel Bilgiler")
        f = QFormLayout(g_personal)
        self.edt_name = QLineEdit()
        self.edt_headline = QLineEdit()
        self.edt_location = QLineEdit()
        self.edt_phone = QLineEdit()
        self.edt_email = QLineEdit()
        f.addRow("Ad Soyad:", self.edt_name)
        f.addRow("Başlık/Ünvan:", self.edt_headline)
        f.addRow("Konum:", self.edt_location)
        f.addRow("Telefon:", self.edt_phone)
        f.addRow("E-posta:", self.edt_email)
        lytL.addWidget(g_personal)

        g_photo = QGroupBox("Fotoğraf")
        ph = QVBoxLayout(g_photo)
        self.lbl_photo = QLabel("Fotoğraf yok")
        self.lbl_photo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_photo.setFixedHeight(140)
        self.btn_photo = QPushButton("Resim Ekle")
        ph.addWidget(self.lbl_photo)
        ph.addWidget(self.btn_photo)
        lytL.addWidget(g_photo)

        g_links = QGroupBox("Linkler (LinkedIn/GitHub/GrabCAD/...)")
        vl = QVBoxLayout(g_links)
        self.lst_links = QListWidget()
        row = QHBoxLayout()
        self.btn_add_link = QPushButton("Link Ekle")
        self.btn_edit_link = QPushButton("Düzenle")
        self.btn_del_link = QPushButton("Sil")
        row.addWidget(self.btn_add_link)
        row.addWidget(self.btn_edit_link)
        row.addWidget(self.btn_del_link)
        vl.addWidget(self.lst_links)
        vl.addLayout(row)
        lytL.addWidget(g_links, 1)

        splitter.addWidget(left)

        # Right
        right = QWidget()
        lytR = QVBoxLayout(right)

        g_sum = QGroupBox("Özet")
        vs = QVBoxLayout(g_sum)
        self.txt_summary = QTextEdit()
        vs.addWidget(self.txt_summary)
        lytR.addWidget(g_sum)

        g_sk = QGroupBox("Yetkinlikler (satır satır)")
        vs2 = QVBoxLayout(g_sk)
        self.txt_skills = QTextEdit()
        self.txt_skills.setPlaceholderText("- Makine tasarımı\n- Proje yönetimi\n- Python / PyQt6 ...")
        vs2.addWidget(self.txt_skills)
        lytR.addWidget(g_sk)

        g_exp = QGroupBox("İş Deneyimi")
        ve = QVBoxLayout(g_exp)
        self.lst_exp = QListWidget()
        re = QHBoxLayout()
        self.btn_add_exp = QPushButton("Deneyim Ekle")
        self.btn_edit_exp = QPushButton("Düzenle")
        self.btn_del_exp = QPushButton("Sil")
        re.addWidget(self.btn_add_exp)
        re.addWidget(self.btn_edit_exp)
        re.addWidget(self.btn_del_exp)
        ve.addWidget(self.lst_exp)
        ve.addLayout(re)
        lytR.addWidget(g_exp, 1)

        g_edu = QGroupBox("Eğitim")
        vE = QVBoxLayout(g_edu)
        self.lst_edu = QListWidget()
        rE = QHBoxLayout()
        self.btn_add_edu = QPushButton("Eğitim Ekle")
        self.btn_edit_edu = QPushButton("Düzenle")
        self.btn_del_edu = QPushButton("Sil")
        rE.addWidget(self.btn_add_edu)
        rE.addWidget(self.btn_edit_edu)
        rE.addWidget(self.btn_del_edu)
        vE.addWidget(self.lst_edu)
        vE.addLayout(rE)
        lytR.addWidget(g_edu, 1)

        splitter.addWidget(right)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        # Signals
        self.btn_new.clicked.connect(self.new_profile)
        self.btn_open.clicked.connect(self.open_profile)
        self.btn_save.clicked.connect(self.save_profile)
        self.btn_saveas.clicked.connect(self.saveas_profile)
        self.btn_docx.clicked.connect(self.export_docx)
        self.btn_pdf.clicked.connect(self.export_pdf)

        self.btn_photo.clicked.connect(self.pick_photo)

        self.btn_add_link.clicked.connect(self.add_link)
        self.btn_edit_link.clicked.connect(self.edit_link)
        self.btn_del_link.clicked.connect(self.delete_link)

        self.btn_add_exp.clicked.connect(self.add_exp)
        self.btn_edit_exp.clicked.connect(self.edit_exp)
        self.btn_del_exp.clicked.connect(self.delete_exp)

        self.btn_add_edu.clicked.connect(self.add_edu)
        self.btn_edit_edu.clicked.connect(self.edit_edu)
        self.btn_del_edu.clicked.connect(self.delete_edu)

        # Update model on edits
        for w in [self.edt_name, self.edt_headline, self.edt_location, self.edt_phone, self.edt_email]:
            w.textChanged.connect(self.sync_from_ui)
        self.txt_summary.textChanged.connect(self.sync_from_ui)
        self.txt_skills.textChanged.connect(self.sync_from_ui)

    # ----- UI <-> Model
    def sync_from_ui(self):
        self.profile.full_name = self.edt_name.text().strip()
        self.profile.headline = self.edt_headline.text().strip()
        self.profile.location = self.edt_location.text().strip()
        self.profile.phone = self.edt_phone.text().strip()
        self.profile.email = self.edt_email.text().strip()
        self.profile.summary = self.txt_summary.toPlainText().strip()
        self.profile.skills = self.txt_skills.toPlainText().strip()

    def load_to_ui(self):
        self.edt_name.setText(self.profile.full_name)
        self.edt_headline.setText(self.profile.headline)
        self.edt_location.setText(self.profile.location)
        self.edt_phone.setText(self.profile.phone)
        self.edt_email.setText(self.profile.email)
        self.txt_summary.setPlainText(self.profile.summary)
        self.txt_skills.setPlainText(self.profile.skills)

        self.refresh_links()
        self.refresh_exp()
        self.refresh_edu()
        self.refresh_photo()

    # ----- Photo
    def pick_photo(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Fotoğraf Seç",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)"
        )
        if not path:
            return
        self.profile.photo_path = path
        self.refresh_photo()

    def refresh_photo(self):
        if self.profile.photo_path and os.path.exists(self.profile.photo_path):
            pix = QPixmap(self.profile.photo_path)
            if not pix.isNull():
                self.lbl_photo.setPixmap(
                    pix.scaled(
                        self.lbl_photo.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    )
                )
                return
        self.lbl_photo.setText("Fotoğraf yok")
        self.lbl_photo.setPixmap(QPixmap())

    # ----- Links
    def refresh_links(self):
        self.lst_links.clear()
        for link in self.profile.links:
            self.lst_links.addItem(QListWidgetItem(f"{link.platform}: {link.url}"))

    def add_link(self):
        dlg = LinkDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            item = dlg.get_item()
            if item.url:
                self.profile.links.append(item)
                self.refresh_links()

    def edit_link(self):
        idx = self.lst_links.currentRow()
        if idx < 0:
            return
        dlg = LinkDialog(self, self.profile.links[idx])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.profile.links[idx] = dlg.get_item()
            self.refresh_links()

    def delete_link(self):
        idx = self.lst_links.currentRow()
        if idx < 0:
            return
        self.profile.links.pop(idx)
        self.refresh_links()

    # ----- Experience
    def refresh_exp(self):
        self.lst_exp.clear()
        for exp in self.profile.experiences:
            date_txt = fmt_range(exp.start_month, exp.start_year, exp.end_month, exp.end_year, exp.ongoing)
            self.lst_exp.addItem(QListWidgetItem(f"{exp.title} — {exp.company} ({date_txt})"))

    def add_exp(self):
        dlg = ExperienceDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            item = dlg.get_item()
            if item.company and item.title:
                self.profile.experiences.append(item)
                self.refresh_exp()

    def edit_exp(self):
        idx = self.lst_exp.currentRow()
        if idx < 0:
            return
        dlg = ExperienceDialog(self, self.profile.experiences[idx])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.profile.experiences[idx] = dlg.get_item()
            self.refresh_exp()

    def delete_exp(self):
        idx = self.lst_exp.currentRow()
        if idx < 0:
            return
        self.profile.experiences.pop(idx)
        self.refresh_exp()

    # ----- Education
    def refresh_edu(self):
        self.lst_edu.clear()
        for edu in self.profile.education:
            date_txt = fmt_range(edu.start_month, edu.start_year, edu.end_month, edu.end_year, edu.ongoing)
            self.lst_edu.addItem(QListWidgetItem(f"{edu.school} — {edu.program} ({date_txt})"))

    def add_edu(self):
        dlg = EducationDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            item = dlg.get_item()
            if item.school and item.program:
                self.profile.education.append(item)
                self.refresh_edu()

    def edit_edu(self):
        idx = self.lst_edu.currentRow()
        if idx < 0:
            return
        dlg = EducationDialog(self, self.profile.education[idx])
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.profile.education[idx] = dlg.get_item()
            self.refresh_edu()

    def delete_edu(self):
        idx = self.lst_edu.currentRow()
        if idx < 0:
            return
        self.profile.education.pop(idx)
        self.refresh_edu()

    # ----- New/Open/Save
    def new_profile(self):
        self.profile = CVProfile()
        self.current_json_path = ""
        self.load_to_ui()

    def open_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, "Profil Aç (JSON)", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.profile = self.profile_from_dict(data)
            self.current_json_path = path
            self.load_to_ui()
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Profil açılamadı:\n{e}")

    def save_profile(self):
        self.sync_from_ui()
        if not self.current_json_path:
            return self.saveas_profile()
        try:
            with open(self.current_json_path, "w", encoding="utf-8") as f:
                json.dump(self.profile_to_dict(), f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "Kaydedildi", "Profil kaydedildi.")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Kaydetme başarısız:\n{e}")

    def saveas_profile(self):
        self.sync_from_ui()
        path, _ = QFileDialog.getSaveFileName(self, "Farklı Kaydet", "", "JSON (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        self.current_json_path = path
        self.save_profile()

    def profile_to_dict(self):
        return {
            "full_name": self.profile.full_name,
            "headline": self.profile.headline,
            "location": self.profile.location,
            "phone": self.profile.phone,
            "email": self.profile.email,
            "summary": self.profile.summary,
            "skills": self.profile.skills,
            "photo_path": self.profile.photo_path,
            "links": [asdict(x) for x in self.profile.links],
            "experiences": [asdict(x) for x in self.profile.experiences],
            "education": [asdict(x) for x in self.profile.education],
        }

    def profile_from_dict(self, d: dict) -> CVProfile:
        p = CVProfile()
        p.full_name = d.get("full_name", "")
        p.headline = d.get("headline", "")
        p.location = d.get("location", "")
        p.phone = d.get("phone", "")
        p.email = d.get("email", "")
        p.summary = d.get("summary", "")
        p.skills = d.get("skills", "")
        p.photo_path = d.get("photo_path", "")

        p.links = [LinkItem(**x) for x in d.get("links", [])]
        p.experiences = [ExperienceItem(**x) for x in d.get("experiences", [])]
        p.education = [EducationItem(**x) for x in d.get("education", [])]
        return p

    # ----- Export
    def export_docx(self):
        self.sync_from_ui()
        path, _ = QFileDialog.getSaveFileName(self, "Word'e Aktar", "", "Word (*.docx)")
        if not path:
            return
        if not path.lower().endswith(".docx"):
            path += ".docx"
        try:
            export_to_docx(self.profile, path)
            QMessageBox.information(self, "Tamam", f"Word oluşturuldu:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Word export başarısız:\n{e}")

    def export_pdf(self):
        self.sync_from_ui()
        path, _ = QFileDialog.getSaveFileName(self, "PDF'e Aktar", "", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            export_to_pdf(self.profile, path)
            QMessageBox.information(self, "Tamam", f"PDF oluşturuldu:\n{path}")
        except Exception as e:
            import traceback
            QMessageBox.critical(
                self,
                "Hata",
                "PDF export başarısız:\n"
                f"{type(e).__name__}: {e}\n\n"
                f"{traceback.format_exc()}"
            )

def main():
    app = QApplication([])
    w = MainWindow()
    w.resize(1200, 750)
    w.show()
    app.exec()

if __name__ == "__main__":
    main()
