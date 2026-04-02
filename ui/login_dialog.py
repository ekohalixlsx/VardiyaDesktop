"""
Vardiya Desktop — Admin Giriş Dialog
Modern, dark-themed login ekranı.
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QCheckBox, QFrame, QApplication
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette, QLinearGradient, QPainter, QBrush, QPixmap, QIcon

from services.settings_service import SettingsService
from ui.styles.theme import ACCENT, DANGER


class LoginDialog(QDialog):
    """Admin giriş ekranı."""

    def __init__(self, settings: SettingsService, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("Vardiya Desktop — Giriş")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        # Responsive boyutlandırma: ekranın %30 genişliği, %60 yüksekliği
        screen = QApplication.primaryScreen().availableGeometry()
        dlg_w = max(380, min(520, int(screen.width() * 0.30)))
        dlg_h = max(460, min(640, int(screen.height() * 0.60)))
        self.setFixedSize(dlg_w, dlg_h)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._setup_ui()
        self._drag_pos = None

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Ana kart
        card = QFrame()
        card.setObjectName("login_card")
        card.setStyleSheet("""
            #login_card {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1A1F36, stop:1 #0F1425);
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,0.08);
            }
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 40, 40, 40)
        card_layout.setSpacing(16)

        # Kapat butonu (sağ üst)
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(28, 28)
        close_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255,255,255,0.1);
                color: rgba(255,255,255,0.6);
                border-radius: 14px;
                font-size: 12px;
                border: none;
            }
            QPushButton:hover {
                background: rgba(239,83,80,0.7);
                color: white;
            }
        """)
        close_btn.clicked.connect(self.reject)
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        close_layout.addWidget(close_btn)
        card_layout.addLayout(close_layout)

        # Logo / İkon
        logo_label = QLabel("🏭")
        logo_label.setFont(QFont("Segoe UI Emoji", 40))
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(logo_label)

        # Başlık
        title = QLabel("Vardiya Desktop")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: white;")
        card_layout.addWidget(title)

        subtitle = QLabel("Yönetici Girişi")
        subtitle.setFont(QFont("Segoe UI", 12))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"color: {ACCENT};")
        card_layout.addWidget(subtitle)

        card_layout.addSpacing(10)

        # Kullanıcı adı
        self.txt_username = QLineEdit()
        self.txt_username.setPlaceholderText("Kullanıcı Adı")
        self.txt_username.setText(self.settings.admin_username)
        self.txt_username.setFixedHeight(46)
        self.txt_username.setStyleSheet(self._input_style())
        card_layout.addWidget(self.txt_username)

        # Şifre
        self.txt_password = QLineEdit()
        self.txt_password.setPlaceholderText("Şifre")
        self.txt_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_password.setFixedHeight(46)
        self.txt_password.setStyleSheet(self._input_style())
        self.txt_password.returnPressed.connect(self._on_login)
        if self.settings.get_remember_me() and self.settings.saved_password:
            self.txt_password.setText(self.settings.saved_password)
        card_layout.addWidget(self.txt_password)

        # Beni hatırla
        self.chk_remember = QCheckBox("Beni Hatırla")
        self.chk_remember.setChecked(self.settings.get_remember_me())
        self.chk_remember.setStyleSheet("color: rgba(255,255,255,0.6); font-size: 12px;")
        card_layout.addWidget(self.chk_remember)

        # Hata mesajı
        self.lbl_error = QLabel("")
        self.lbl_error.setStyleSheet(f"color: {DANGER}; font-size: 12px;")
        self.lbl_error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_error.setFixedHeight(20)
        card_layout.addWidget(self.lbl_error)

        # Giriş butonu
        btn_login = QPushButton("Giriş Yap")
        btn_login.setFixedHeight(50)
        btn_login.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        btn_login.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT};
                color: white;
                border-radius: 12px;
                border: none;
            }}
            QPushButton:hover {{
                background-color: #00ACC1;
            }}
            QPushButton:pressed {{
                background-color: #00838F;
            }}
        """)
        btn_login.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_login.clicked.connect(self._on_login)
        card_layout.addWidget(btn_login)

        card_layout.addStretch()

        # Script URL bilgi
        url_label = QLabel("Apps Script URL ayarlanmamışsa Ayarlar'dan ekleyin." if not self.settings.script_url else "✅ API bağlantısı yapılandırıldı")
        url_label.setFont(QFont("Segoe UI", 10))
        url_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        url_label.setStyleSheet("color: rgba(255,255,255,0.4);")
        url_label.setWordWrap(True)
        card_layout.addWidget(url_label)

        main_layout.addWidget(card)

    def _input_style(self) -> str:
        return f"""
            QLineEdit {{
                background: rgba(255,255,255,0.07);
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 10px;
                padding: 8px 14px;
                color: white;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border-color: {ACCENT};
                background: rgba(255,255,255,0.10);
            }}
            QLineEdit::placeholder {{
                color: rgba(255,255,255,0.35);
            }}
        """

    def _on_login(self):
        username = self.txt_username.text().strip()
        password = self.txt_password.text()
        if self.settings.verify_admin(username, password):
            self.settings.set_remember_me(self.chk_remember.isChecked())
            if self.chk_remember.isChecked():
                self.settings.saved_password = password
            else:
                self.settings.saved_password = ""
            self.accept()
        else:
            self.lbl_error.setText("❌ Kullanıcı adı veya şifre hatalı!")
            self.txt_password.clear()
            self.txt_password.setFocus()

    # Sürükleme desteği (frameless window)
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() == Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint() - self._drag_pos
            self.move(self.pos() + delta)
            self._drag_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
