"""
Vardiya Desktop — Tema ve Stil Tanımları
PerformansDesktop ile uyumlu renk paleti ve bileşenler.
"""

# ==========================================
# RENK PALETİ
# ==========================================

PRIMARY = "#1B2838"
PRIMARY_DARK = "#101822"
PRIMARY_LIGHT = "#243447"
ACCENT = "#26C6DA"
ACCENT_DARK = "#00ACC1"

BACKGROUND = "#F4F6F9"
CARD_BACKGROUND = "#FFFFFF"
SURFACE = "#FFFFFF"

TEXT_PRIMARY = "#1A1F36"
TEXT_SECONDARY = "#6B7280"
TEXT_ON_PRIMARY = "#FFFFFF"
TEXT_ON_ACCENT = "#FFFFFF"

DANGER = "#EF5350"
SUCCESS = "#66BB6A"
WARNING = "#FFA726"

BORDER = "#E5E7EB"
DIVIDER = "#F0F0F0"

GRADIENT_TEAL = ("#26C6DA", "#00897B")
GRADIENT_AMBER = ("#FFA726", "#F57C00")
GRADIENT_PURPLE = ("#8B5CF6", "#6D28D9")

LOGIN_BG_TOP = "#1A1F36"
LOGIN_BG_BOTTOM = "#0F1425"

# ==========================================
# QSS STYLESHEET
# ==========================================

MAIN_STYLESHEET = f"""
/* === GLOBAL === */
QMainWindow, QDialog {{
    background-color: {BACKGROUND};
    font-family: 'Segoe UI', 'Inter', sans-serif;
}}

QWidget {{
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
    color: {TEXT_PRIMARY};
}}

/* === SIDEBAR === */
#sidebar {{
    background-color: {PRIMARY};
    border: none;
    min-width: 230px;
    max-width: 230px;
}}

#sidebar_title {{
    color: {TEXT_ON_PRIMARY};
    font-size: 17px;
    font-weight: bold;
    padding: 20px 16px 4px 16px;
}}

#sidebar_subtitle {{
    color: rgba(255, 255, 255, 0.5);
    font-size: 11px;
    padding: 0px 16px 16px 16px;
}}

#sidebar_list {{
    background-color: transparent;
    border: none;
    outline: none;
    padding: 4px 8px;
}}

#sidebar_list QScrollBar:horizontal {{
    height: 0px;
    background: none;
}}

#sidebar_list::item {{
    color: rgba(255, 255, 255, 0.7);
    padding: 12px 16px;
    border-radius: 10px;
    margin: 2px 0px;
    font-size: 14px;
}}

#sidebar_list::item:selected {{
    background-color: rgba(38, 198, 218, 0.2);
    color: {ACCENT};
    font-weight: bold;
}}

#sidebar_list::item:hover:!selected {{
    background-color: rgba(255, 255, 255, 0.08);
    color: {TEXT_ON_PRIMARY};
}}

/* === HEADER BAR === */
#header_bar {{
    background-color: {CARD_BACKGROUND};
    border-bottom: 1px solid {BORDER};
    min-height: 56px;
    max-height: 56px;
}}

#header_title {{
    font-size: 18px;
    font-weight: bold;
    color: {TEXT_PRIMARY};
    padding-left: 16px;
}}

#connection_label {{
    font-size: 12px;
    padding-right: 16px;
}}

/* === CARDS === */
QFrame#card {{
    background-color: {CARD_BACKGROUND};
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 16px;
}}

/* === BUTTONS === */
QPushButton {{
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
    font-size: 13px;
    min-height: 32px;
    cursor: pointer;
}}

#btn_accent {{
    background-color: {ACCENT};
    color: {TEXT_ON_ACCENT};
}}
#btn_accent:hover {{
    background-color: {ACCENT_DARK};
}}
#btn_accent:pressed {{
    background-color: #00838F;
}}

#btn_danger {{
    background-color: {DANGER};
    color: white;
}}
#btn_danger:hover {{
    background-color: #E53935;
}}

#btn_secondary {{
    background-color: {BACKGROUND};
    color: {TEXT_SECONDARY};
    border: 1px solid {BORDER};
}}
#btn_secondary:hover {{
    background-color: {BORDER};
}}

#btn_success {{
    background-color: {SUCCESS};
    color: white;
}}
#btn_success:hover {{
    background-color: #4CAF50;
}}

#btn_warning {{
    background-color: {WARNING};
    color: white;
}}
#btn_warning:hover {{
    background-color: #FB8C00;
}}

/* === TABLE === */
QTableWidget {{
    background-color: {CARD_BACKGROUND};
    border: 1px solid {BORDER};
    border-radius: 8px;
    gridline-color: {DIVIDER};
    selection-background-color: rgba(38, 198, 218, 0.15);
    selection-color: {TEXT_PRIMARY};
    font-size: 13px;
}}

QTableWidget::item {{
    padding: 6px 8px;
    border-bottom: 1px solid {DIVIDER};
}}

QTableWidget::item:selected {{
    background-color: rgba(38, 198, 218, 0.15);
}}

QHeaderView::section {{
    background-color: {PRIMARY};
    color: {TEXT_ON_PRIMARY};
    padding: 8px 10px;
    border: none;
    font-weight: bold;
    font-size: 12px;
}}

QHeaderView::section:first {{
    border-top-left-radius: 8px;
}}

QHeaderView::section:last {{
    border-top-right-radius: 8px;
}}

/* === INPUTS === */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {{
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 12px;
    background-color: {CARD_BACKGROUND};
    font-size: 13px;
    min-height: 20px;
}}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
    border-color: {ACCENT};
}}

QComboBox::drop-down {{
    border: none;
    padding-right: 8px;
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {TEXT_SECONDARY};
    margin-right: 8px;
}}

QComboBox QAbstractItemView {{
    background-color: {CARD_BACKGROUND};
    border: 1px solid {BORDER};
    border-radius: 8px;
    selection-background-color: rgba(38, 198, 218, 0.15);
    padding: 4px;
}}

/* === SCROLLBAR === */
QScrollBar:vertical {{
    background-color: transparent;
    width: 8px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: rgba(0, 0, 0, 0.15);
    min-height: 30px;
    border-radius: 4px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: rgba(0, 0, 0, 0.25);
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    height: 0;
    background: none;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 8px;
}}

QScrollBar::handle:horizontal {{
    background-color: rgba(0, 0, 0, 0.15);
    min-width: 30px;
    border-radius: 4px;
}}

/* === LABELS === */
QLabel {{
    color: {TEXT_PRIMARY};
}}

/* === STATUSBAR === */
QStatusBar {{
    background-color: {CARD_BACKGROUND};
    border-top: 1px solid {BORDER};
    color: {TEXT_SECONDARY};
    font-size: 12px;
}}

/* === TOOLTIP === */
QToolTip {{
    background-color: {PRIMARY};
    color: {TEXT_ON_PRIMARY};
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}}

/* === MESSAGE BOX === */
QMessageBox {{
    background-color: {CARD_BACKGROUND};
}}

/* === PROGRESS BAR === */
QProgressBar {{
    background-color: {BORDER};
    border: none;
    border-radius: 3px;
    max-height: 6px;
    text-align: center;
}}

QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: 3px;
}}

/* === LIST WIDGET === */
QListWidget {{
    background-color: {CARD_BACKGROUND};
    border: 1px solid {BORDER};
    border-radius: 8px;
    outline: none;
}}

QListWidget::item {{
    padding: 10px 12px;
    border-radius: 6px;
    margin: 2px 4px;
}}

QListWidget::item:selected {{
    background-color: rgba(38, 198, 218, 0.15);
    color: {ACCENT};
    font-weight: bold;
}}

QListWidget::item:hover:!selected {{
    background-color: {BACKGROUND};
}}

/* === CHECK BOX === */
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid {BORDER};
    background-color: white;
}}

QCheckBox::indicator:checked {{
    background-color: {ACCENT};
    border-color: {ACCENT};
}}
"""
