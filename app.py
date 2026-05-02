import sys, time, os, traceback
from datetime import datetime
from pathlib import Path

try:
    from dotenv import load_dotenv
    # Load .env from same directory as executable
    env_path = Path(sys.argv[0]).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
except ImportError:
    pass

# ── Firebase Integration ──────────────────────────────────────────────────────

_db = None           # Firestore client
_initialized = False # Initialization flag

def _get_key_path() -> str:
    """Resolve serviceAccountKey.json in both dev and PyInstaller bundle modes."""
    exe_dir = Path(sys.argv[0]).parent
    key_beside_exe = exe_dir / "serviceAccountKey.json"
    if key_beside_exe.exists():
        return str(key_beside_exe)

    source_dir = Path(__file__).parent
    key_beside_source = source_dir / "serviceAccountKey.json"
    if key_beside_source.exists():
        return str(key_beside_source)

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        key_in_bundle = Path(meipass) / "serviceAccountKey.json"
        if key_in_bundle.exists():
            return str(key_in_bundle)
    return ""

def init_firebase() -> bool:
    """Initialize Firebase Admin SDK and verify write access."""
    global _db, _initialized
    if _initialized:
        return _db is not None
    _initialized = True
    key_path = _get_key_path()
    if not key_path:
        return False
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
        if not firebase_admin._apps:
            cred = credentials.Certificate(key_path)
            firebase_admin.initialize_app(cred)
        _db = firestore.client()
        
        # Verification test (silent)
        test_ref = _db.collection("connection_tests").document("status")
        from datetime import datetime as dt
        test_ref.set({
            "last_test": dt.now().isoformat(),
            "status": "connected",
            "environment": "bundled" if getattr(sys, 'frozen', False) else "source"
        })
        return True
    except Exception:
        _db = None
        return False

def log_login(email: str) -> None:
    """Log a login event to the 'logins' collection (History Mode)."""
    if _db is None:
        return
    try:
        from datetime import datetime as dt
        now = dt.now()
        _db.collection("logins").add({
            "email": email,
            "login_time": now.strftime("%H:%M:%S"),
            "date": now.strftime("%d, %B, %Y")
        })
        print(f"[Firebase] Login logged for: {email}")
    except Exception as e:
        print(f"[Firebase] log_login error: {e}")

# ── Application Logic ─────────────────────────────────────────────────────────

from PySide6.QtCore import QObject, QThread, Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QFileDialog,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QHeaderView,
    QProgressBar,
    QSpinBox,
    QAbstractSpinBox,
    QComboBox,
    QCheckBox,
    QScrollArea,
    QMenu,
    QPlainTextEdit,
    QTextEdit,
)
from PySide6.QtGui import QPainter, QPainterPath, QColor, QRadialGradient, QLinearGradient, QBrush, QPen, QDesktopServices
from PySide6.QtCore import QRectF, QSize, QUrl




class EnvelopeIcon(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(120, 100)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw the main envelope body (light blue)
        body_color = QColor("#D1E0F3")
        path = QPainterPath()
        path.addRoundedRect(QRectF(10, 30, 100, 60), 8, 8)
        painter.fillPath(path, body_color)

        # Draw the front flap (darker blue)
        flap_color = QColor("#3B6FE8")
        flap_path = QPainterPath()
        flap_path.moveTo(10, 30)
        flap_path.lineTo(60, 65)
        flap_path.lineTo(110, 30)
        flap_path.lineTo(110, 90)
        flap_path.lineTo(10, 90)
        flap_path.closeSubpath()
        painter.fillPath(flap_path, flap_color)

        # Draw the top flap (lighter blue, slightly open)
        top_flap_color = QColor("#8FB8ED")
        top_flap = QPainterPath()
        top_flap.moveTo(10, 30)
        top_flap.lineTo(60, 5)
        top_flap.lineTo(110, 30)
        top_flap.closeSubpath()
        painter.fillPath(top_flap, top_flap_color)

        # White highlight lines
        painter.setPen(QPen(QColor(255, 255, 255, 180), 1.5))
        painter.drawLine(10, 30, 60, 65)
        painter.drawLine(110, 30, 60, 65)


class CheckIcon(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(20, 20)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Green circle
        painter.setBrush(QColor("#4ADE80"))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, 20, 20)

        # White tick
        painter.setPen(QPen(Qt.white, 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawLine(6, 10, 9, 13)
        painter.drawLine(9, 13, 14, 7)


class WelcomePage(QWidget):
    connect_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background Gradient
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#EEF2F7"))
        gradient.setColorAt(1, QColor("#E3EAF4"))
        painter.fillRect(self.rect(), gradient)

        # Subtle lighter blobs
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 80))
        
        # Top-right blob
        painter.drawEllipse(self.width() - 150, -50, 300, 300)
        # Bottom-left blob
        painter.drawEllipse(-100, self.height() - 200, 350, 350)
        
        # Center-right-ish blob
        painter.drawEllipse(self.width() - 300, self.height() // 2, 200, 200)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Branded Navbar
        navbar = QWidget()
        navbar.setFixedHeight(48)
        navbar.setObjectName("welcomeNavbar")
        navbar.setStyleSheet("""
            QWidget#welcomeNavbar {
                background-color: #FFFFFF;
                border-bottom: 1px solid #E2E8F0;
            }
        """)
        navbar_layout = QHBoxLayout(navbar)
        navbar_layout.setContentsMargins(20, 0, 20, 0)
        navbar_layout.setSpacing(10)

        # Logo Mark (Minimalist Dot)
        logo_mark = QLabel()
        logo_mark.setFixedSize(10, 10)
        logo_mark.setStyleSheet("background-color: #16A34A; border-radius: 2px;")
        
        # Brand Name (Nimble + Hire)
        brand_name = QLabel()
        brand_name.setStyleSheet("background: transparent; font-size: 16px; font-weight: 700;")
        brand_name.setText('<span style="color: #1a2a1a;">Nimble</span><span style="color: #16A34A;">Hire</span>')

        navbar_layout.addWidget(logo_mark, alignment=Qt.AlignVCenter)
        navbar_layout.addWidget(brand_name, alignment=Qt.AlignVCenter)
        navbar_layout.addStretch()
        main_layout.addWidget(navbar)

        center_widget = QWidget()
        center_widget.setStyleSheet("background: transparent;")
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(60, 80, 60, 80)
        center_layout.setSpacing(28)
        center_layout.setAlignment(Qt.AlignCenter)

        # 1. Icon
        icon_wrapper = QHBoxLayout()
        icon_wrapper.addWidget(EnvelopeIcon(), alignment=Qt.AlignCenter)
        center_layout.addLayout(icon_wrapper)

        # 2. Headline
        headline = QLabel("Let's organize your hiring inbox")
        headline.setStyleSheet("""
            QLabel {
                color: #1a2a3a;
                font-size: 32px;
                font-weight: 800;
                background: transparent;
            }
        """)
        headline.setAlignment(Qt.AlignCenter)
        center_layout.addWidget(headline)

        # 3. Subtitle
        subtitle = QLabel("Scan applications, rank candidates, and instantly see who to interview.")
        subtitle.setStyleSheet("""
            QLabel {
                color: #64748b;
                font-size: 16px;
                font-weight: 400;
                background: transparent;
            }
        """)
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        center_layout.addWidget(subtitle)

        # 4. Buttons
        button_container = QWidget()
        button_container.setStyleSheet("background: transparent;")
        button_container.setFixedWidth(360)
        button_layout = QVBoxLayout(button_container)
        button_layout.setContentsMargins(0, 20, 0, 10)
        button_layout.setSpacing(12)

        connect_btn = QPushButton("Connect Gmail")
        connect_btn.setMinimumHeight(52)
        connect_btn.setCursor(Qt.PointingHandCursor)
        connect_btn.clicked.connect(self.connect_clicked.emit)
        connect_btn.setStyleSheet("""
            QPushButton {
                background-color: #3B6FE8;
                color: white;
                border-radius: 12px;
                font-size: 16px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #2563EB;
            }
        """)

        button_layout.addWidget(connect_btn)
        center_layout.addWidget(button_container, alignment=Qt.AlignCenter)

        # 5. Divider
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFrameShadow(QFrame.Plain)
        divider.setFixedWidth(400)
        divider.setStyleSheet("color: #e2e8f0; border: 0.5px solid #e2e8f0;")
        center_layout.addWidget(divider, alignment=Qt.AlignCenter)

        # 6. Trust Line
        trust_layout = QHBoxLayout()
        trust_layout.setSpacing(8)
        trust_icon = QLabel("🔒") # Simple unicode lock
        trust_text = QLabel("Runs locally. Your emails never leave your system.")
        trust_text.setStyleSheet("color: #94a3b8; font-size: 13px;")
        trust_layout.addStretch()
        trust_layout.addWidget(trust_icon)
        trust_layout.addWidget(trust_text)
        trust_layout.addStretch()
        center_layout.addLayout(trust_layout)

        # 7. Feature Checklist
        checklist_container = QWidget()
        checklist_container.setStyleSheet("background: transparent;")
        checklist_layout = QVBoxLayout(checklist_container)
        checklist_layout.setSpacing(10)
        checklist_layout.setContentsMargins(0, 10, 0, 0)
        
        features = ["Read all applications", "Extract resumes", "Rank candidates", "Highlight top matches"]
        for feat in features:
            item_layout = QHBoxLayout()
            item_layout.addWidget(CheckIcon())
            item_label = QLabel(feat)
            item_label.setStyleSheet("color: #475569; font-size: 14px; font-weight: 500;")
            item_layout.addWidget(item_label)
            item_layout.addStretch()
            
            row_widget = QWidget()
            row_widget.setLayout(item_layout)
            checklist_layout.addWidget(row_widget, alignment=Qt.AlignHCenter)

        center_layout.addWidget(checklist_container)
        center_layout.addStretch()

        main_layout.addWidget(center_widget)


class LoginPage(QWidget):
    login_clicked = Signal(str, str)
    back_clicked = Signal()

    def clear_form(self):
        self.email_input.clear()
        self.pass_input.clear()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def set_verifying(self, verifying: bool, error_msg: str = ""):
        """Toggle UI state during verification."""
        if verifying:
            self.next_btn.setText("Verifying Credentials...")
            self.next_btn.setEnabled(False)
            self.email_input.setEnabled(False)
            self.pass_input.setEnabled(False)
            self.error_label.hide()
        else:
            self.next_btn.setText("Next")
            self.next_btn.setEnabled(True)
            self.email_input.setEnabled(True)
            self.pass_input.setEnabled(True)
            if error_msg:
                self.error_label.setText(f"{error_msg}")
                self.error_label.show()
            else:
                self.error_label.hide()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Background Gradient (Matching WelcomePage)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#EEF2F7"))
        gradient.setColorAt(1, QColor("#E3EAF4"))
        painter.fillRect(self.rect(), gradient)

        # Subtle lighter blobs
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 80))
        painter.drawEllipse(self.width() - 150, -50, 300, 300)
        painter.drawEllipse(-100, self.height() - 200, 350, 350)

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 1. Navbar (Matching WelcomePage)
        navbar = QWidget()
        navbar.setFixedHeight(48)
        navbar.setObjectName("loginNavbar")
        navbar.setStyleSheet("QWidget#loginNavbar { background-color: #FFFFFF; border-bottom: 1px solid #E2E8F0; }")
        nav_layout = QHBoxLayout(navbar)
        nav_layout.setContentsMargins(20, 0, 20, 0)
        
        logo_mark = QLabel()
        logo_mark.setFixedSize(10, 10)
        logo_mark.setStyleSheet("background-color: #16A34A; border-radius: 2px;")
        brand_name = QLabel()
        brand_name.setStyleSheet("background: transparent; font-size: 16px; font-weight: 700;")
        brand_name.setText('<span style="color: #1a2a1a;">Nimble</span><span style="color: #16A34A;">Hire</span>')
        nav_layout.addWidget(logo_mark, alignment=Qt.AlignVCenter)
        nav_layout.addWidget(brand_name, alignment=Qt.AlignVCenter)
        nav_layout.addStretch()
        layout.addWidget(navbar)

        # 2. Main Content
        content_wrap = QVBoxLayout()
        content_wrap.setAlignment(Qt.AlignCenter)
        content_wrap.setContentsMargins(40, 20, 40, 40)
        
        # Heading
        title = QLabel("Connect your Gmail")
        title.setStyleSheet("color: #1a2a3a; font-size: 28px; font-weight: 800; background: transparent;")
        subtitle = QLabel("Enter your Gmail address and App Password to get started")
        subtitle.setStyleSheet("color: #64748b; font-size: 14px; background: transparent;")
        content_wrap.addWidget(title, alignment=Qt.AlignCenter)
        content_wrap.addWidget(subtitle, alignment=Qt.AlignCenter)
        content_wrap.addSpacing(24)

        # Form Card
        form_card = QFrame()
        form_card.setFixedWidth(460)
        form_card.setObjectName("authCard")
        form_card.setStyleSheet("""
            QFrame#authCard {
                background: white;
                border: 1px solid #EBE5D9;
                border-radius: 20px;
            }
        """)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(32, 32, 32, 32)
        form_layout.setSpacing(16)

        email_label = QLabel("Gmail address")
        email_label.setObjectName("fieldLabel")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("you@gmail.com")
        self.email_input.setMinimumHeight(48)

        pass_label = QLabel("Gmail App Password")
        pass_label.setObjectName("fieldLabel")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.Password)
        self.pass_input.setPlaceholderText("16-character code")
        self.pass_input.setMinimumHeight(48)

        self.error_label = QLabel("")
        self.error_label.setObjectName("loginError")
        self.error_label.setWordWrap(True)
        self.error_label.setAlignment(Qt.AlignCenter)
        self.error_label.setStyleSheet("""
            QLabel#loginError {
                color: #EF4444;
                background-color: #FEF2F2;
                border: 1px solid #FEE2E2;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
                font-weight: 600;
            }
        """)
        self.error_label.hide()
        form_layout.addWidget(self.error_label)

        self.next_btn = QPushButton("Next")
        self.next_btn.setFixedHeight(56) # Increased height to prevent text clipping
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.setStyleSheet("""
            QPushButton {
                background-color: #3B6FE8;
                color: white;
                border-radius: 14px;
                font-size: 15px;
                font-weight: 700;
                padding: 0 12px;
                font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
            }
            QPushButton:hover { background-color: #2563EB; }
            QPushButton:disabled { 
                background-color: #94A3B8; 
                color: #FFFFFF; 
                border: 1px solid #7E95AD;
            }
        """)
        self.next_btn.clicked.connect(lambda: self.login_clicked.emit(self.email_input.text(), self.pass_input.text()))

        self.back_btn = QPushButton("Back")
        self.back_btn.setObjectName("secondaryButton")
        self.back_btn.setMinimumHeight(44)
        self.back_btn.clicked.connect(self.back_clicked.emit)

        form_layout.addWidget(email_label)
        form_layout.addWidget(self.email_input)
        form_layout.addWidget(pass_label)
        form_layout.addWidget(self.pass_input)
        form_layout.addWidget(self.next_btn)
        form_layout.addWidget(self.back_btn)
        content_wrap.addWidget(form_card, alignment=Qt.AlignCenter)

        # 3. Instruction Card
        content_wrap.addSpacing(24)
        instr_card = QFrame()
        instr_card.setFixedWidth(460)
        instr_card.setObjectName("instrCard")
        instr_card.setStyleSheet("""
            QFrame#instrCard {
                background-color: #F0FAF4;
                border-left: 4px solid #16A34A;
                border-radius: 8px;
            }
        """)
        instr_layout = QVBoxLayout(instr_card)
        instr_layout.setContentsMargins(20, 18, 20, 18)
        instr_layout.setSpacing(10)

        instr_title = QLabel("How to create your App Password")
        instr_title.setStyleSheet("color: #1a2a1a; font-size: 14px; font-weight: 700; background: transparent;")
        instr_layout.addWidget(instr_title)

        steps = [
            "Enable 2-Step Verification in your Google account first",
            "Open — <a href='https://myaccount.google.com/apppasswords' style='color: #3B6FE8; text-decoration: none;'>myaccount.google.com/apppasswords</a>",
            "In 'Select app' choose Mail",
            "In 'Select device' choose Other (Custom name)",
            "Type any name like IMAP Access",
            "Google will give you a 16-character password",
            "Copy and paste it in the field above"
        ]

        for i, step in enumerate(steps, 1):
            s_layout = QHBoxLayout()
            s_layout.setSpacing(10)
            num = QLabel(str(i))
            num.setFixedSize(18, 18)
            num.setAlignment(Qt.AlignCenter)
            num.setStyleSheet("color: white; background-color: #16A34A; border-radius: 9px; font-size: 10px; font-weight: 800;")
            
            txt = QLabel(step)
            txt.setStyleSheet("color: #475569; font-size: 12px; background: transparent;")
            txt.setWordWrap(True)
            txt.setOpenExternalLinks(True) # Handles the clickable link
            
            s_layout.addWidget(num, alignment=Qt.AlignTop)
            s_layout.addWidget(txt)
            instr_layout.addLayout(s_layout)

        content_wrap.addWidget(instr_card, alignment=Qt.AlignCenter)
        content_wrap.addStretch()
        layout.addLayout(content_wrap)


class CriteriaPage(QWidget):
    start_analysis = Signal(dict)
    change_creds_clicked = Signal()
    back_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.jd_path = ""
        self.output_path = ""
        self.setup_ui()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#EEF2F7"))
        gradient.setColorAt(1, QColor("#E3EAF4"))
        painter.fillRect(self.rect(), gradient)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 80))
        painter.drawEllipse(self.width() - 150, -50, 300, 300)
        painter.drawEllipse(-100, self.height() - 200, 350, 350)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Navbar
        navbar = QWidget()
        navbar.setFixedHeight(48)
        navbar.setObjectName("whiteNavbar")
        navbar.setStyleSheet("QWidget#whiteNavbar { background-color: #FFFFFF; border-bottom: 1px solid #E2E8F0; }")
        nav_layout = QHBoxLayout(navbar)
        nav_layout.setContentsMargins(20, 0, 20, 0)
        logo_mark = QLabel()
        logo_mark.setFixedSize(10, 10)
        logo_mark.setStyleSheet("background-color: #16A34A; border-radius: 2px;")
        brand_name = QLabel()
        brand_name.setStyleSheet("background: transparent; font-size: 16px; font-weight: 700;")
        brand_name.setText('<span style="color: #1a2a1a;">Nimble</span><span style="color: #16A34A;">Hire</span>')
        nav_layout.addWidget(logo_mark, alignment=Qt.AlignVCenter)
        nav_layout.addWidget(brand_name, alignment=Qt.AlignVCenter)
        nav_layout.addStretch()
        main_layout.addWidget(navbar)

        # 2. Scroll Area for Content
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background: transparent;")
        
        container = QWidget()
        container.setObjectName("scrollContainer")
        container.setStyleSheet("QWidget#scrollContainer { background: transparent; }")
        scroll_layout = QVBoxLayout(container)
        scroll_layout.setContentsMargins(40, 40, 40, 60)
        scroll_layout.setSpacing(28)
        scroll_layout.setAlignment(Qt.AlignHCenter)

        # 3. Header
        header_wrap = QVBoxLayout()
        icon_label = QLabel("📋")
        icon_label.setStyleSheet("font-size: 48px; background: transparent;")
        icon_label.setAlignment(Qt.AlignCenter)
        header_wrap.addWidget(icon_label)

        title = QLabel("Set up your criteria")
        title.setStyleSheet("color: #1a2a3a; font-size: 32px; font-weight: 800; background: transparent;")
        subtitle = QLabel("Paste a job description and we'll find the best candidates for you.")
        subtitle.setStyleSheet("color: #64748b; font-size: 16px; background: transparent;")
        header_wrap.addWidget(title, alignment=Qt.AlignCenter)
        header_wrap.addWidget(subtitle, alignment=Qt.AlignCenter)
        scroll_layout.addLayout(header_wrap)

        # 3. Section 1 — Essentials
        ess_card = QFrame()
        ess_card.setFixedWidth(660)
        ess_card.setObjectName("contentCard")
        ess_card.setStyleSheet("""
            QFrame#contentCard { background: white; border: 1px solid #E5E0D8; border-radius: 12px; }
            QLabel { background: transparent; }
            QLabel#blueLabel { color: #3B6FE8; font-size: 14px; font-weight: 700; }
        """)
        ess_layout = QVBoxLayout(ess_card)
        ess_layout.setContentsMargins(28, 24, 28, 28)
        ess_layout.setSpacing(20)

        sect_header = QHBoxLayout()
        check_icon = QLabel("🔵")
        check_icon.setFixedSize(16, 16)
        label_text = QLabel("Section 1 — Essentials <span style='color: #94a3b8; font-weight: 400;'>(Always visible)</span>")
        label_text.setStyleSheet("font-size: 14px; font-weight: 700; color: #1e293b;")
        dots_menu = QLabel("•••")
        dots_menu.setStyleSheet("color: #94a3b8;")
        sect_header.addWidget(check_icon)
        sect_header.addWidget(label_text)
        sect_header.addStretch()
        sect_header.addWidget(dots_menu)
        ess_layout.addLayout(sect_header)

        # Role Name
        role_wrap = QVBoxLayout()
        role_label = QLabel("Role Name")
        role_label.setObjectName("blueLabel")
        self.role_input = QLineEdit()
        self.role_input.setPlaceholderText("e.g. AI Engineering Intern")
        self.role_input.setMinimumHeight(48)
        role_wrap.addWidget(role_label)
        role_wrap.addWidget(self.role_input)
        ess_layout.addLayout(role_wrap)

        # Job Description (Upload)
        jd_wrap = QVBoxLayout()
        jd_label = QLabel("Job Description")
        jd_label.setObjectName("blueLabel")
        jd_btn = QPushButton("Choose File (PDF or DOCX)")
        jd_btn.setMinimumHeight(48)
        jd_btn.setObjectName("blueOutlineBtn")
        jd_btn.setStyleSheet("""
            QPushButton#blueOutlineBtn {
                background: white; border: 1.5px solid #3B6FE8; color: #3B6FE8;
                border-radius: 8px; font-weight: 700;
            }
            QPushButton#blueOutlineBtn:hover { background: #F0F7FF; }
        """)
        jd_btn.clicked.connect(self.pick_jd)
        self.jd_status = QLabel("No file selected")
        self.jd_status.setStyleSheet("color: #64748b; font-size: 12px;")
        jd_wrap.addWidget(jd_label)
        jd_wrap.addWidget(jd_btn)
        jd_wrap.addWidget(self.jd_status)
        ess_layout.addLayout(jd_wrap)

        # Storage
        st_wrap = QVBoxLayout()
        st_label = QLabel("Storage Location")
        st_label.setObjectName("blueLabel")
        st_btn = QPushButton("Choose Folder")
        st_btn.setMinimumHeight(48)
        st_btn.setObjectName("blueOutlineBtn")
        st_btn.setStyleSheet("""
            QPushButton#blueOutlineBtn {
                background: white; border: 1.5px solid #3B6FE8; color: #3B6FE8;
                border-radius: 8px; font-weight: 700;
            }
            QPushButton#blueOutlineBtn:hover { background: #F0F7FF; }
        """)
        st_btn.clicked.connect(self.pick_folder)
        self.st_status = QLabel("No folder selected")
        self.st_status.setStyleSheet("color: #64748b; font-size: 12px;")
        st_wrap.addWidget(st_label)
        st_wrap.addWidget(st_btn)
        st_wrap.addWidget(self.st_status)
        ess_layout.addLayout(st_wrap)

        scroll_layout.addWidget(ess_card, alignment=Qt.AlignCenter)

        # 4. Customize (Optional)
        cust_card = QFrame()
        cust_card.setFixedWidth(660)
        cust_card.setObjectName("contentCard")
        cust_card.setStyleSheet("""
            QFrame#contentCard { background: white; border: 1px solid #E5E0D8; border-radius: 12px; }
            QLabel { background: transparent; }
        """)
        cust_layout = QVBoxLayout(cust_card)
        cust_layout.setContentsMargins(16, 16, 16, 16)
        cust_layout.setSpacing(0)

        cust_header_btn = QPushButton()
        cust_header_btn.setMinimumHeight(24)
        cust_header_btn.setCursor(Qt.PointingHandCursor)
        cust_header_btn.clicked.connect(self.toggle_customize)
        cust_header_btn.setStyleSheet("QPushButton { border: none; background: transparent; text-align: left; }")
        
        h_layout = QHBoxLayout(cust_header_btn)
        h_layout.setContentsMargins(12, 0, 12, 0)
        gear_icon = QLabel("⚙️")
        gear_text = QLabel("Customize <span style='color: #94a3b8; font-weight: 400;'>(Optional)</span>")
        gear_text.setStyleSheet("font-size: 14px; font-weight: 700; color: #1e293b;")
        self.arrow_label = QLabel("▼")
        self.arrow_label.setStyleSheet("color: #94a3b8;")
        h_layout.addWidget(gear_icon)
        h_layout.addWidget(gear_text)
        h_layout.addStretch()
        h_layout.addWidget(self.arrow_label)
        cust_layout.addWidget(cust_header_btn)

        # Hidden area
        self.cust_body = QWidget()
        self.cust_body.setVisible(False)
        cust_inner = QVBoxLayout(self.cust_body)
        cust_inner.setContentsMargins(12, 10, 12, 15)
        cust_inner.setSpacing(20) # Increased spacing to prevent overlap

        # Controls
        subj_wrap = QVBoxLayout()
        subj_wrap.setSpacing(8)
        subj_label = QLabel("Email subject")
        subj_label.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 600; margin-bottom: 2px;")
        self.subj_input = QLineEdit()
        self.subj_input.setPlaceholderText("Override role name for subject filtering")
        self.subj_input.setMinimumHeight(48)
        subj_wrap.addWidget(subj_label)
        subj_wrap.addWidget(self.subj_input)
        cust_inner.addLayout(subj_wrap)

        time_wrap = QHBoxLayout()
        time_label = QLabel("Time range")
        time_label.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 600;")
        
        # Compact SpinBox with Controls
        spin_ctrls = QHBoxLayout()
        spin_ctrls.setSpacing(8)
        
        btn_minus = QPushButton("-")
        btn_plus = QPushButton("+")
        for btn in (btn_minus, btn_plus):
            btn.setFixedSize(38, 38)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #F0F7FF; border: 1.5px solid #3B6FE8;
                    color: #3B6FE8; border-radius: 6px; font-size: 24px; font-weight: 900;
                    font-family: Arial, sans-serif; padding: 0px; margin: 0px;
                }
                QPushButton:hover { background-color: #3B6FE8; color: white; }
            """)

        self.time_spin = QSpinBox()
        self.time_spin.setRange(1, 365)
        self.time_spin.setValue(7)
        self.time_spin.setSuffix(" days")
        self.time_spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.time_spin.setAlignment(Qt.AlignCenter)
        self.time_spin.setMinimumHeight(44)
        self.time_spin.setFixedWidth(110)
        
        btn_minus.clicked.connect(self.time_spin.stepDown)
        btn_plus.clicked.connect(self.time_spin.stepUp)
        
        spin_ctrls.addWidget(btn_minus)
        spin_ctrls.addWidget(self.time_spin)
        spin_ctrls.addWidget(btn_plus)
        
        time_wrap.addWidget(time_label)
        time_wrap.addSpacing(40) # Fixed spacing to keep boxes near title
        time_wrap.addLayout(spin_ctrls)
        time_wrap.addStretch()   # Push everything to the left
        cust_inner.addLayout(time_wrap)

        self.attach_check = QCheckBox("Only emails with attachments")
        self.attach_check.setStyleSheet("color: #1e293b; font-size: 14px; font-weight: 600;")
        cust_inner.addWidget(self.attach_check)

        out_wrap = QHBoxLayout()
        # "Top candidates" now acts as the primary row label
        out_label = QLabel("Top candidates")
        out_label.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 600;")
        
        out_row = QHBoxLayout()
        out_row.setSpacing(10)

        self.out_input = QLineEdit()
        self.out_input.setText("10")
        self.out_input.setAlignment(Qt.AlignCenter)
        self.out_input.setMinimumHeight(38)
        self.out_input.setFixedWidth(60) # Fits 3 digits precisely
        self.out_input.setStyleSheet("""
            QLineEdit { border-radius: 6px; font-weight: 800; }
        """)

        out_picker_btn = QPushButton("▼")
        out_picker_btn.setFixedSize(38, 38)
        out_picker_btn.setCursor(Qt.PointingHandCursor)
        out_picker_btn.setStyleSheet("""
            QPushButton {
                background-color: #F0F7FF; border: 1.5px solid #3B6FE8;
                color: #3B6FE8; border-radius: 6px; font-size: 18px; font-weight: 900;
                font-family: Arial, sans-serif; padding: 0px; margin: 0px;
            }
            QPushButton:hover { background-color: #3B6FE8; color: white; }
        """)
        
        # Dropdown Menu Logic for Predefined Values
        def show_menu():
            menu = QMenu(self)
            menu.setStyleSheet("""
                QMenu { background-color: white; border: 1px solid #EBE5D9; border-radius: 8px; }
                QMenu::item { padding: 8px 24px; color: #1e293b; }
                QMenu::item:selected { background-color: #F0F7FF; color: #3B6FE8; }
            """)
            for val in ["10", "25", "50", "100", "150", "200"]:
                action = menu.addAction(val)
                action.triggered.connect(lambda checked=False, v=val: self.out_input.setText(v))
            menu.exec(out_picker_btn.mapToGlobal(out_picker_btn.rect().bottomLeft()))
        
        out_picker_btn.clicked.connect(show_menu)

        out_row.addWidget(self.out_input)
        out_row.addWidget(out_picker_btn)
        
        out_wrap.addWidget(out_label)
        out_wrap.addSpacing(32) # Fixed spacing to keep boxes near title
        out_wrap.addLayout(out_row)
        out_wrap.addStretch()   # Push everything to the left
        cust_inner.addLayout(out_wrap)

        # Send Reply Email checkbox + dropdown template
        self.reply_check = QCheckBox("Send reply email to candidates")
        self.reply_check.setStyleSheet("color: #1e293b; font-size: 14px; font-weight: 600; margin-top: 5px;")
        self.reply_check.toggled.connect(self.toggle_reply_template)
        cust_inner.addWidget(self.reply_check)

        # Editable email template (hidden by default)
        self.reply_template_widget = QWidget()
        self.reply_template_widget.setVisible(False)
        reply_tpl_layout = QVBoxLayout(self.reply_template_widget)
        reply_tpl_layout.setContentsMargins(0, 8, 0, 0)
        reply_tpl_layout.setSpacing(6)

        reply_tpl_label = QLabel("Reply Email Template")
        reply_tpl_label.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 600;")
        reply_tpl_layout.addWidget(reply_tpl_label)

        self.reply_template_edit = QTextEdit()
        self.reply_template_edit.setMinimumHeight(160)
        self.reply_template_edit.setPlaceholderText("Write your reply email here...")
        self.reply_template_edit.setStyleSheet("""
            QTextEdit {
                background: #FAFAFA; border: 1.5px solid #E2E8F0; border-radius: 8px;
                padding: 12px; font-size: 13px; color: #1e293b; font-family: 'Segoe UI', sans-serif;
            }
            QTextEdit:focus { border-color: #3B6FE8; }
        """)
        default_template = (
            "Dear Candidate,\n\n"
            "Thank you for applying to our open position. We have reviewed your application "
            "and would like to connect with you for the next round.\n\n"
            "We will reach out shortly with further details.\n\n"
            "Best Regards,\n"
            "Hiring Team"
        )
        self.reply_template_edit.setPlainText(default_template)
        reply_tpl_layout.addWidget(self.reply_template_edit)

        cust_inner.addWidget(self.reply_template_widget)

        cust_layout.addWidget(self.cust_body)
        scroll_layout.addWidget(cust_card, alignment=Qt.AlignCenter)

        # 5. Find Button
        find_btn = QPushButton("Find Top Candidates for This Role")
        find_btn.setFixedWidth(420)
        find_btn.setMinimumHeight(56)
        find_btn.setCursor(Qt.PointingHandCursor)
        find_btn.setStyleSheet("""
            QPushButton {
                background-color: #3B6FE8; color: white; border-radius: 12px;
                font-size: 16px; font-weight: 700;
            }
            QPushButton:hover { background-color: #2563EB; }
        """)
        find_btn.clicked.connect(self.submit)
        scroll_layout.addWidget(find_btn, alignment=Qt.AlignCenter)
        
        scroll_area.setWidget(container)
        main_layout.addWidget(scroll_area)
        
        # Change Credentials Button (Bottom Left, Integrated)
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(40, 0, 40, 30)
        
        self.creds_btn = QPushButton("🔑 Change Credentials")
        self.creds_btn.setMinimumHeight(44)
        self.creds_btn.setCursor(Qt.PointingHandCursor)
        self.creds_btn.setObjectName("secondaryButton")
        self.creds_btn.setStyleSheet("""
            QPushButton#secondaryButton {
                background: transparent; border: 1.5px solid #E2E8F0; color: #64748B;
                border-radius: 8px; font-weight: 600; padding: 0 16px;
                font-size: 13px;
            }
            QPushButton#secondaryButton:hover { background: #FFFFFF; color: #3B6FE8; border-color: #3B6FE8; }
        """)
        self.creds_btn.clicked.connect(self.change_creds_clicked.emit)
        
        footer_layout.addWidget(self.creds_btn)
        footer_layout.addStretch()
        main_layout.addLayout(footer_layout)

    def pick_jd(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Choose Job Description", "", "Documents (*.pdf *.docx)")
        if file_path:
            self.jd_path = file_path
            self.jd_status.setText(Path(file_path).name)
            self.jd_status.setStyleSheet("color: #3B6FE8; font-weight: 600;")

    def pick_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder_path:
            self.output_path = folder_path
            self.st_status.setText(folder_path)
            self.st_status.setStyleSheet("color: #3B6FE8; font-weight: 600;")

    def toggle_customize(self):
        visible = self.cust_body.isVisible()
        self.cust_body.setVisible(not visible)
        self.arrow_label.setText("▲" if not visible else "▼")

    def toggle_reply_template(self, checked):
        self.reply_template_widget.setVisible(checked)

    def submit(self):
        role = self.role_input.text().strip()
        if not role:
            QMessageBox.warning(self, "Role Required", "Please enter the Role Name.")
            return
        if not self.jd_path:
            QMessageBox.warning(self, "JD Required", "Please select a Job Description file.")
            return
        if not self.output_path:
            QMessageBox.warning(self, "Folder Required", "Please select a Storage Location.")
            return

        # Save reply template to disk if enabled
        reply_enabled = self.reply_check.isChecked()
        reply_body = ""
        if reply_enabled:
            reply_body = self.reply_template_edit.toPlainText().strip()
            if reply_body:
                template_path = Path(self.output_path) / "reply_template.txt"
                template_path.parent.mkdir(parents=True, exist_ok=True)
                template_path.write_text(reply_body, encoding="utf-8")

        data = {
            "role_name": role,
            "jd_path": self.jd_path,
            "output_path": self.output_path,
            "subject_override": self.subj_input.text().strip(),
            "time_range": self.time_spin.value(),
            "attachment_filter": self.attach_check.isChecked(),
            "send_reply": reply_enabled,
            "reply_body": reply_body,
            "output_count": int(self.out_input.text()) if self.out_input.text().isdigit() else 10
        }
        self.start_analysis.emit(data)

class CandidateCard(QFrame):
    clicked = Signal(dict)
    view_details_clicked = Signal(dict)
    shortlist_changed = Signal(str, bool)

    def __init__(self, candidate, is_shortlisted=False, parent=None):
        super().__init__(parent)
        self.candidate = candidate
        self.is_shortlisted = is_shortlisted
        self.setProperty("selected", False)
        self.setup_ui()

    def setup_ui(self):
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(120)
        self.setObjectName("candidateCard")
        self.update_style()
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        # Avatar
        self.avatar = QLabel("👤")
        self.avatar.setFixedSize(44, 44)
        self.avatar.setAlignment(Qt.AlignCenter)
        self.avatar.setStyleSheet("""
            background-color: #F0F7FF; border-radius: 22px; 
            font-size: 20px; border: 1px solid #E2E8F0;
        """)
        
        # Info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)
        
        name_score = QHBoxLayout()
        self.name_l = QLabel(f"{self.candidate['sender_name']} — {self.candidate['score']}")
        self.name_l.setStyleSheet("color: #1e293b; font-size: 15px; font-weight: 700;")
        
        name_score.addWidget(self.name_l)
        name_score.addStretch()
        
        
        btn_row = QHBoxLayout()
        self.star_btn = QPushButton("⭐ Shortlist" if not self.is_shortlisted else "🌟 Shortlisted")
        self.star_btn.setCheckable(True)
        self.star_btn.setChecked(self.is_shortlisted)
        self.star_btn.setFixedWidth(110)
        self.star_btn.setStyleSheet("""
            QPushButton { 
                background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px;
                color: #64748b; font-size: 11px; font-weight: 600; padding: 4px;
            }
            QPushButton:checked { background: #FEF3C7; border: 1px solid #FCD34D; color: #92400E; }
        """)
        
        self.view_btn = QPushButton("View Details")
        self.view_btn.setFixedWidth(90)
        self.view_btn.setStyleSheet("""
            QPushButton {
                background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px;
                color: #64748b; font-size: 11px; font-weight: 600; padding: 4px;
            }
            QPushButton:hover { background: #E2E8F0; }
        """)
        
        btn_row.addWidget(self.star_btn)
        btn_row.addWidget(self.view_btn)
        btn_row.addStretch()

        info_layout.addLayout(name_score)
        info_layout.addLayout(btn_row)

        # Score Badge
        self.score_badge = QLabel(f"{self.candidate['score']}")
        self.score_badge.setFixedSize(36, 24)
        self.score_badge.setAlignment(Qt.AlignCenter)
        self.score_badge.setStyleSheet("""
            background-color: #3B6FE8; color: white; 
            border-radius: 6px; font-size: 12px; font-weight: 800;
        """)

        layout.addWidget(self.avatar)
        layout.addLayout(info_layout)
        layout.addWidget(self.score_badge)

        self.star_btn.clicked.connect(self.on_star_toggled)
        self.view_btn.clicked.connect(lambda: self.view_details_clicked.emit(self.candidate))

    def on_star_toggled(self, checked):
        self.is_shortlisted = checked
        self.star_btn.setText("⭐ Shortlist" if not checked else "🌟 Shortlisted")
        self.shortlist_changed.emit(self.candidate['sender_email'], checked)

    def update_style(self):
        selected = self.property("selected")
        if selected:
            self.setStyleSheet("QFrame#candidateCard { background: #F0F7FF; border: 2px solid #3B6FE8; border-radius: 12px; }")
        else:
            self.setStyleSheet("QFrame#candidateCard { background: white; border: 1px solid #E2E8F0; border-radius: 12px; }")

    def mousePressEvent(self, event):
        self.clicked.emit(self.candidate)
        super().mousePressEvent(event)

class CandidateDetailPanel(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("background: white; border-radius: 16px; border: 1px solid #E2E8F0;")
        
        self.container = QFrame()
        self.container.setObjectName("detailPanel")
        self.container.setStyleSheet("QFrame#detailPanel { background: white; }")
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(35, 30, 35, 30)
        self.layout.setSpacing(10)
        
        self.empty_label = QLabel("Select a candidate to view full analysis")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet("color: #94a3b8; font-size: 16px; font-weight: 500;")
        self.layout.addWidget(self.empty_label)
        self.setWidget(self.container)

        # Details Content Container (Encapsulates everything except the empty label)
        self.details_content = QWidget()
        self.details_layout = QVBoxLayout(self.details_content)
        self.details_layout.setContentsMargins(0, 0, 0, 0)
        self.details_layout.setSpacing(10)

        # Header Section (Name - Score)
        self.header_row = QHBoxLayout()
        self.name_l = QLabel("")
        self.name_l.setStyleSheet("color: #1e293b; font-size: 28px; font-weight: 800;")
        self.header_row.addWidget(self.name_l)
        self.header_row.addStretch()
        self.details_layout.addLayout(self.header_row)

        # Email ID
        self.email_l = QLabel("")
        self.email_l.setStyleSheet("color: #64748b; font-size: 16px; font-weight: 500; margin-bottom: 5px;")
        self.details_layout.addWidget(self.email_l)

        # Scores Breakdown Row
        self.score_row = QHBoxLayout()
        self.score_row.setSpacing(15)
        
        self.resume_score_badge = QFrame()
        self.resume_score_badge.setStyleSheet("background: #EFF6FF; border: 1px solid #DBEAFE; border-radius: 8px;")
        res_layout = QVBoxLayout(self.resume_score_badge)
        res_layout.setContentsMargins(12, 8, 12, 8)
        res_title = QLabel("RESUME SCORE")
        res_title.setStyleSheet("color: #1E40AF; font-size: 10px; font-weight: 800; letter-spacing: 0.5px;")
        self.resume_score_l = QLabel("0")
        self.resume_score_l.setStyleSheet("color: #1E40AF; font-size: 20px; font-weight: 800;")
        res_layout.addWidget(res_title)
        res_layout.addWidget(self.resume_score_l)
        
        self.score_row.addWidget(self.resume_score_badge)
        self.score_row.addStretch()
        self.details_layout.addLayout(self.score_row)

        # Primary Action Button
        self.resume_btn = QPushButton("📄 View Original Resume")
        self.resume_btn.setFixedHeight(52)
        self.resume_btn.setMinimumWidth(260)
        self.resume_btn.setCursor(Qt.PointingHandCursor)
        self.resume_btn.setStyleSheet("""
            QPushButton { 
                background: #3B6FE8; color: white; border-radius: 10px; 
                font-size: 15px; font-weight: 700; margin-top: 10px;
            }
            QPushButton:hover { background: #2563EB; }
        """)
        self.details_layout.addWidget(self.resume_btn, alignment=Qt.AlignLeft)

        self.sim_label = QLabel("Similarities & Signals:")
        self.sim_label.setStyleSheet("color: #1e293b; font-size: 18px; font-weight: 700; margin-top: 25px;")
        self.details_layout.addWidget(self.sim_label)

        self.signals_scroll = QScrollArea()
        self.signals_scroll.setFixedHeight(300)
        self.signals_scroll.setWidgetResizable(True)
        self.signals_scroll.setFrameShape(QFrame.NoFrame)
        self.signals_scroll.setStyleSheet("background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px;")
        
        self.signals_container = QWidget()
        self.signals_container.setStyleSheet("background: transparent;")
        self.signals_box = QVBoxLayout(self.signals_container)
        self.signals_box.setSpacing(6)
        self.signals_box.setContentsMargins(15, 12, 15, 12)
        self.signals_box.addStretch()
        
        self.signals_scroll.setWidget(self.signals_container)
        self.details_layout.addWidget(self.signals_scroll)

        # Layout integration
        self.layout.addWidget(self.details_content)
        self.details_content.hide()
        
        self.layout.addStretch()
        self.resume_btn.clicked.connect(self.on_resume_clicked)

    def display_candidate(self, candidate):
        self.candidate = candidate
        self.empty_label.hide()
        self.details_content.show()

        # Update Info
        self.name_l.setText(f"{candidate['sender_name']} — {candidate['score']}")
        self.email_l.setText(candidate['sender_email'])
        self.resume_score_l.setText(str(candidate['resume_score']))

        # Update Signals
        while self.signals_box.count():
            item = self.signals_box.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            
        # Keywords display (showing JD matches & signals)
        keywords = candidate.get("matched_keywords", [])
        if not keywords:
            keywords = ["Contextual matching found"]
            
        for kw in keywords[:15]:  # Show top 15 matches for clean UI
            row_widget = QWidget()
            row_widget.setFixedHeight(32) # Fixed height to prevent overlap
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)
            
            bullet = QLabel("•")
            bullet.setStyleSheet("color: #3B6FE8; font-size: 20px; font-weight: 800;")
            bullet.setFixedWidth(15)
            
            # Use chipping style for better separation
            txt = QLabel(kw.title())
            txt.setStyleSheet("""
                color: #334155; 
                font-size: 14px; 
                font-weight: 600;
                background-color: #F1F5F9;
                padding: 4px 8px;
                border-radius: 4px;
            """)
            
            row_layout.addWidget(bullet)
            row_layout.addWidget(txt)
            row_layout.addStretch()
            self.signals_box.addWidget(row_widget)

    def on_resume_clicked(self):
        folder = Path(self.candidate['folder_path'])
        # Find first pdf or docx
        for f in folder.iterdir():
            if f.suffix.lower() in ('.pdf', '.docx'):
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(f.absolute())))
                return
        QMessageBox.information(self, "No Resume", "No original Resume (PDF/DOCX) found in candidate folder.")

class ProcessingPage(QWidget):
    back_clicked = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor("#EEF2F7"))
        gradient.setColorAt(1, QColor("#E3EAF4"))
        painter.fillRect(self.rect(), gradient)
        
        # Soft blobs
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(255, 255, 255, 120))
        painter.drawEllipse(self.width() - 250, -100, 400, 400)
        painter.drawEllipse(-100, self.height() - 200, 350, 350)

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Navbar (Brand-only)
        navbar = QWidget()
        navbar.setFixedHeight(48)
        navbar.setObjectName("whiteNavbar")
        navbar.setStyleSheet("QWidget#whiteNavbar { background-color: #FFFFFF; border-bottom: 1px solid #E2E8F0; }")
        nav_layout = QHBoxLayout(navbar)
        nav_layout.setContentsMargins(20, 0, 20, 0)
        logo_mark = QLabel()
        logo_mark.setFixedSize(10, 10)
        logo_mark.setStyleSheet("background-color: #16A34A; border-radius: 2px;")
        brand_name = QLabel()
        brand_name.setStyleSheet("background: transparent; font-size: 16px; font-weight: 700;")
        brand_name.setText('<span style="color: #1a2a1a;">Nimble</span><span style="color: #16A34A;">Hire</span>')
        nav_layout.addWidget(logo_mark, alignment=Qt.AlignVCenter)
        nav_layout.addWidget(brand_name, alignment=Qt.AlignVCenter)
        nav_layout.addStretch()
        main_layout.addWidget(navbar)

        # Content Wrap (Scroll Area)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setStyleSheet("background: transparent;")
        main_layout.addWidget(self.scroll_area)
        
        container = QWidget()
        container.setObjectName("scrollContainer")
        container.setStyleSheet("QWidget#scrollContainer { background: transparent; }")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(40, 60, 40, 60)
        layout.setSpacing(32)
        layout.setAlignment(Qt.AlignHCenter)

        # 2. Illustration & Title
        header_wrap = QVBoxLayout()
        header_wrap.setSpacing(12)
        
        # Illustration (Mock using a nice card icon)
        ill_label = QLabel("📂")
        ill_label.setStyleSheet("font-size: 64px; background: transparent;")
        ill_label.setAlignment(Qt.AlignCenter)
        header_wrap.addWidget(ill_label)

        title = QLabel("Processing your applications...")
        title.setStyleSheet("color: #1a2a3a; font-size: 32px; font-weight: 800; background: transparent;")
        title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("You don't need to read every email — we'll highlight the best ones.")
        subtitle.setStyleSheet("color: #64748b; font-size: 16px; background: transparent;")
        subtitle.setAlignment(Qt.AlignCenter)
        header_wrap.addWidget(title)
        header_wrap.addWidget(subtitle)
        layout.addLayout(header_wrap)

        # 3. Progress Card
        prog_card = QFrame()
        prog_card.setFixedWidth(660)
        prog_card.setObjectName("contentCard")
        prog_card.setStyleSheet("QFrame#contentCard { background: white; border: 1px solid #E5E0D8; border-radius: 12px; }")
        prog_layout = QVBoxLayout(prog_card)
        prog_layout.setContentsMargins(32, 24, 32, 24)
        prog_layout.setSpacing(16)

        self.pbar = QProgressBar()
        self.pbar.setRange(0, 100)
        self.pbar.setValue(0)
        self.pbar.setTextVisible(False)
        self.pbar.setFixedHeight(12)
        self.pbar.setStyleSheet("""
            QProgressBar { background-color: #F1F5F9; border-radius: 6px; border: none; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3B82F6, stop:1 #60A5FA); border-radius: 6px; }
        """)
        
        self.time_rem_label = QLabel("Estimating time...")
        self.time_rem_label.setStyleSheet("color: #64748b; font-size: 13px; font-weight: 500;")
        
        prog_layout.addWidget(self.pbar)
        prog_layout.addWidget(self.time_rem_label)
        layout.addWidget(prog_card, alignment=Qt.AlignCenter)

        # 4. Details Card
        det_card = QFrame()
        det_card.setFixedWidth(660)
        det_card.setObjectName("contentCard")
        det_card.setStyleSheet("QFrame#contentCard { background: white; border: 1px solid #E5E0D8; border-radius: 12px; }")
        det_layout = QVBoxLayout(det_card)
        det_layout.setContentsMargins(32, 24, 32, 24)
        det_layout.setSpacing(20)

        self.scanned_row = self._create_stat_row("✉️", "Emails scanned:", "0 / 0")
        self.ident_row = self._create_stat_row("👤", "Candidates identified:", "0")
        self.matches_row = self._create_stat_row("⭐", "Strong matches found:", "0")
        
        det_layout.addLayout(self.scanned_row[0])
        det_layout.addLayout(self.ident_row[0])
        det_layout.addLayout(self.matches_row[0])
        
        # Status Row (Bottom)
        det_layout.addSpacing(8)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #F1F5F9; background: #F1F5F9;")
        det_layout.addWidget(line)
        
        status_h = QHBoxLayout()
        self.spinner = QLabel("🔄")
        self.spinner.setStyleSheet("font-size: 14px;")
        self.status_msg = QLabel("Initializing engine...")
        self.status_msg.setStyleSheet("color: #64748b; font-size: 13px;")
        status_h.addWidget(self.spinner)
        status_h.addWidget(self.status_msg)
        status_h.addStretch()
        det_layout.addLayout(status_h)

        layout.addWidget(det_card, alignment=Qt.AlignCenter)
        layout.addStretch()
        
        self.scroll_area.setWidget(container)


    def _create_stat_row(self, icon, label, initial_val):
        h = QHBoxLayout()
        icon_l = QLabel(icon)
        icon_l.setStyleSheet("font-size: 16px;")
        label_l = QLabel(label)
        label_l.setStyleSheet("color: #1e293b; font-size: 14px; font-weight: 500;")
        val_l = QLabel(initial_val)
        val_l.setStyleSheet("color: #1e293b; font-size: 14px; font-weight: 700;")
        h.addWidget(icon_l)
        h.addWidget(label_l)
        h.addStretch()
        h.addWidget(val_l)
        return h, val_l

    def update_progress(self, data: dict):
        if 'scanned' in data and 'total_to_scan' in data:
            current = data['scanned']
            total = data['total_to_scan']
            if total > 0:
                percent = int((current / total) * 100)
                self.pbar.setValue(percent)
                self.scanned_row[1].setText(f"{current} / {total}")
                
                # Simple time estimate logic
                rem = max(0, total - current)
                mins = (rem // 40) + 1 # Assumes 40 per min roughly
                self.time_rem_label.setText(f"{mins} min remaining")

        if 'identified' in data:
            self.ident_row[1].setText(str(data['identified']))
        
        if 'strong_matches' in data:
            self.matches_row[1].setText(str(data['strong_matches']))
            
        if 'status' in data:
            self.status_msg.setText(data['status'])

    def reset(self):
        self.pbar.setValue(0)
        self.time_rem_label.setText("Estimating time...")
        self.scanned_row[1].setText("0 / 0")
        self.ident_row[1].setText("0")
        self.matches_row[1].setText("0")
        self.status_msg.setText("Initializing...")

import imapclient
import email
import re
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pypdf import PdfReader
from docx import Document
import io

import spacy

# Load SpaCy model (Lazy loading to avoid delay on startup)
_nlp = None
def get_nlp():
    global _nlp
    if _nlp is None:
        try:
            # Module-based loading is the most robust for PyInstaller
            import en_core_web_sm
            _nlp = en_core_web_sm.load()
        except Exception:
            # Fallback for development if not installed as a package
            import spacy
            _nlp = spacy.load("en_core_web_sm")
    return _nlp

# --- Logic Constants & Helpers ---
def extract_pdf_text(data):
    try:
        reader = PdfReader(io.BytesIO(data))
        text = ""
        for page in reader.pages:
            text += (page.extract_text() or "")
        return text
    except Exception as e:
        print(f"Error parsing PDF: {e}")
        return ""

def extract_docx_text(data):
    try:
        doc = Document(io.BytesIO(data))
        return "\n".join([p.text for p in doc.paragraphs])
    except Exception as e:
        print(f"Error parsing DOCX: {e}")
        return ""

TECHNICAL_BLACKLIST = {
    "job", "role", "candidate", "experience", "work", "daily", "responsibility", "team", "year",
    "member", "description", "requirement", "qualification", "process", "company", "skill",
    "background", "position", "office", "opportunity", "environment", "culture", "person"
}

def extract_intelligent_keywords(text):
    """Uses SpaCy to find Tech Entities and Noun Phrases in the JD."""
    nlp = get_nlp()
    doc = nlp(text.lower())
    keyword_weights = {}
    
    # 1. Grab technical n-grams (Noun Chunks like "Machine Learning")
    for chunk in doc.noun_chunks:
        # Ignore chunks that are just stopwords or blacklisted words
        clean_chunk = " ".join([t.lemma_ for t in chunk if not t.is_stop and t.lemma_ not in TECHNICAL_BLACKLIST])
        if len(clean_chunk) > 3:
            keyword_weights[clean_chunk] = 2.0 # Phrases are high value
            
    # 2. Grab individual Proper Nouns and Nouns (if not already part of weighted chunk)
    for token in doc:
        if (token.pos_ in ("PROPN", "NOUN")) and not token.is_stop:
            lemma = token.lemma_
            if lemma not in TECHNICAL_BLACKLIST and len(lemma) > 2:
                # If it's a Proper Noun but not in chunks, give it high weight
                weight = 2.0 if token.pos_ == "PROPN" else 1.0
                keyword_weights[lemma] = max(keyword_weights.get(lemma, 0), weight)
            
    return keyword_weights

def evaluate_relevance(text, jd_weights):
    """Calculates a 0-100 score using a Dynamic Elastic Saturation model (80/20)."""
    if not jd_weights:
        return 0, []
        
    text = text.lower()
    nlp = get_nlp()
    doc = nlp(text)
    
    # Get all lemmas and phrases from the target text (resume)
    text_content = text 
    text_lemmas = {token.lemma_ for token in doc if not token.is_stop}
    
    # --- Step 1: Dynamic Technical Saturation (80 Points) ---
    # We define 'Saturation' as matching about 15-20 core technical terms
    # This prevents dry/long JDs from diluting the score.
    sorted_weights = sorted(jd_weights.values(), reverse=True)
    # Goal is cumulative mass of top 18 core items (or all if fewer than 18)
    saturation_goal = sum(sorted_weights[:18]) if len(sorted_weights) > 0 else 1
    
    earned_mass = 0
    jd_matches = []
    
    for term, weight in jd_weights.items():
        if term in text_content or term in text_lemmas:
            earned_mass += weight
            jd_matches.append(term)
            
    # Technical score capped at 80 pts (The Saturation Point)
    tech_score = min(80, (earned_mass / saturation_goal) * 80)
    
    # --- Step 2: Excellence Signals (20 Points) ---
    bonus_score = 0
    signals = []
    
    # 1. High Velocity Signals (Portfolio) - 7 pts
    if any(m in text for m in ["github.com", "portfolio", "deployed", "shipped", "built and"]):
        bonus_score += 7
        signals.append("Project Portfolio")
        
    # 2. Seniority/Leadership - 7 pts
    if any(m in text_lemmas for m in ["senior", "lead", "architect", "principal", "manager"]):
        bonus_score += 7
        signals.append("Leadership Experience")
        
    # 3. Academic Foundation - 6 pts
    edu_markers = ["bs", "ms", "cs", "computer science", "university", "master", "bachelor"]
    if any(m in text_lemmas for m in edu_markers):
        bonus_score += 6
        signals.append("Academic Foundation")

    final_total = round(tech_score + bonus_score)
    # Ensure a very high technical aligner gets a 'Premium' score
    return min(100, final_total), list(set(signals + jd_matches[:12]))

class GmailAuthWorker(QObject):
    """Background worker to verify Gmail credentials."""
    authenticated = Signal()
    failed = Signal(str)

    def __init__(self, email, password):
        super().__init__()
        self.email = email
        self.password = password

    def run(self):
        try:
            import imapclient
            # Timeout set for quick verification
            with imapclient.IMAPClient("imap.gmail.com", ssl=True, timeout=10) as client:
                client.login(self.email, self.password)
                self.authenticated.emit()
        except Exception as e:
            err_str = str(e)
            if "AUTHENTICATIONFAILED" in err_str or "Invalid credentials" in err_str:
                self.failed.emit("Incorrect Gmail address or App Password. Please check and try again.")
            else:
                self.failed.emit("Failed to connect to Google. Check your internet connection.")

class ProcessingWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)
    progress = Signal(dict)

    def __init__(self, gmail_user: str, app_password: str, job_description_path: str, output_dir: str, subject_filter: str, days: int, attachments_only: bool = False) -> None:
        super().__init__()
        self.gmail_user = gmail_user
        self.app_password = app_password
        self.job_description_path = job_description_path
        self.output_dir = Path(output_dir)
        self.subject_filter = subject_filter.lower()
        self.days = days
        self.attachments_only = attachments_only

    def run(self) -> None:
        try:
            # 1. Load JD
            self.progress.emit({"status": "Initializing NLP Engine..."})
            jd_text = ""
            if self.job_description_path.endswith('.pdf'):
                jd_text = extract_pdf_text(open(self.job_description_path, 'rb').read())
            elif self.job_description_path.endswith('.docx'):
                jd_text = extract_docx_text(open(self.job_description_path, 'rb').read())
            else:
                jd_text = open(self.job_description_path, 'r').read()
            
            jd_lemmas = extract_intelligent_keywords(jd_text)

            # 2. Connect to Gmail
            self.progress.emit({"status": "Scanning Inbox..."})
            with imapclient.IMAPClient("imap.gmail.com", ssl=True) as client:
                client.login(self.gmail_user, self.app_password)
                client.select_folder("INBOX", readonly=True)
                
                since_date = datetime.date.today() - datetime.timedelta(days=self.days)
                uids = client.search(["SINCE", since_date.strftime("%d-%b-%Y")])
                total = len(uids)
                self.progress.emit({"status": f"Found {total} emails. Filtering...", "total_to_scan": total, "scanned": 0})

                candidates = []
                strong_matches = 0
                identified_count = 0
                for i, uid in enumerate(uids):
                    fetch = client.fetch([uid], ["ENVELOPE", "RFC822"])
                    data = fetch[uid]
                    envelope = data[b"ENVELOPE"]
                    subject = (envelope.subject or b"").decode(errors="replace")
                    
                    if self.subject_filter not in subject.lower():
                        self.progress.emit({"scanned": i + 1, "total_to_scan": total})
                        continue

                    # Subject matched! Count it as identified immediately
                    identified_count += 1
                    sender_email = f"{envelope.from_[0].mailbox.decode()}@{envelope.from_[0].host.decode()}"
                    sender_name = envelope.from_[0].name.decode(errors="replace") if envelope.from_[0].name else sender_email
                    
                    self.progress.emit({
                        "status": f"Parsing: {sender_name}",
                        "scanned": i + 1,
                        "total_to_scan": total,
                        "identified": identified_count,
                        "strong_matches": strong_matches
                    })

                    # Prepare folder early to save attachments
                    folder_name = re.sub(r'[<>:"/\\|?*]', '', sender_name).strip()
                    folder_path = self.output_dir / folder_name
                    folder_path.mkdir(exist_ok=True)

                    # Parse email body & attachments
                    raw = data[b"RFC822"]
                    msg = email.message_from_bytes(raw)
                    body = ""
                    resume_text = ""
                    attachments = []
                    
                    for part in msg.walk():
                        if part.get_content_maintype() == 'multipart': continue
                        filename = part.get_filename()
                        payload = part.get_payload(decode=True)
                        if not payload: continue
                        
                        if filename:
                            if filename.lower().endswith('.pdf'):
                                attachments.append(filename)
                                (folder_path / filename).write_bytes(payload) # SAVE PDF
                                res_txt = extract_pdf_text(payload)
                                resume_text += res_txt
                            elif filename.lower().endswith('.docx'):
                                attachments.append(filename)
                                (folder_path / filename).write_bytes(payload) # SAVE DOCX
                                res_txt = extract_docx_text(payload)
                                resume_text += res_txt
                        else:
                            charset = part.get_content_charset() or 'utf-8'
                            body += payload.decode(charset, errors='replace')

                    if self.attachments_only and not attachments:
                        continue

                    # Final Scoring (100% Resume-Based with Excellence Boost)
                    resume_score, resume_keys = score_text(resume_text, jd_lemmas)
                    final_score = resume_score
                    email_score = 0 # Not used for ranking
                    
                    if final_score >= 80: 
                        strong_matches += 1

                    # Save Body
                    (folder_path / "email_body.txt").write_text(body, encoding="utf-8")
                    
                    candidate = {
                        "uid": uid,
                        "sender_name": sender_name,
                        "sender_email": sender_email,
                        "score": final_score,
                        "resume_score": resume_score,
                        "email_score": email_score,
                        "matched_keywords": list(set(resume_keys)),
                        "folder_path": str(folder_path)
                    }
                    candidates.append(candidate)
                    
                    # Update status with final counts
                    self.progress.emit({
                        "status": f"Analyzed: {sender_name}",
                        "scanned": i + 1,
                        "total_to_scan": total,
                        "identified": len(candidates),
                        "strong_matches": strong_matches
                    })

                self.finished.emit({"success": True, "candidates": candidates})

        except Exception as e:
            self.failed.emit(str(e))


def send_reply_email(smtp_user, smtp_pass, to_email, to_name, subject, body):
    """Send a single reply email via Gmail SMTP."""
    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = to_email
    msg["Subject"] = f"Re: {subject}"
    
    # Personalize: replace 'Dear Candidate' with actual name if possible
    personalized_body = body.replace("Dear Candidate", f"Dear {to_name}")
    msg.attach(MIMEText(personalized_body, "plain"))
    return msg


class ReplyWorker(QObject):
    """Background worker to send reply emails via SMTP."""
    finished = Signal(dict)
    failed = Signal(str)
    progress = Signal(dict)

    def __init__(self, smtp_user, smtp_pass, candidates, subject, body):
        super().__init__()
        self.smtp_user = smtp_user
        self.smtp_pass = smtp_pass
        self.candidates = candidates
        self.subject = subject
        self.body = body

    def run(self):
        sent = 0
        failed = 0
        errors = []
        total = len(self.candidates)

        try:
            self.progress.emit({"status": "Connecting to Gmail SMTP...", "sent": 0, "total": total})
            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(self.smtp_user, self.smtp_pass)
                self.progress.emit({"status": "Connected. Sending replies...", "sent": 0, "total": total})

                for i, candidate in enumerate(self.candidates):
                    to_email = candidate.get("sender_email", "")
                    to_name = candidate.get("sender_name", "Candidate")
                    if not to_email:
                        failed += 1
                        continue

                    try:
                        msg = send_reply_email(self.smtp_user, self.smtp_pass, to_email, to_name, self.subject, self.body)
                        server.sendmail(self.smtp_user, to_email, msg.as_string())
                        sent += 1
                    except Exception as e:
                        failed += 1
                        errors.append(f"{to_name}: {e}")

                    self.progress.emit({
                        "status": f"Sent to {to_name} ({i+1}/{total})",
                        "sent": sent,
                        "total": total
                    })

            self.finished.emit({"sent": sent, "failed": failed, "errors": errors})
        except Exception as e:
            self.failed.emit(f"SMTP Error: {str(e)}")

class HiringAutomationWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Hiring Automation")
        self.resize(1120, 760)

        self.gmail_user = ""
        self.app_password = ""
        self.job_description_path = ""
        self.output_dir = ""
        self.subject_filter = ""
        self.current_results = []
        self.worker_thread = None
        self.worker = None
        self.shortlisted_emails = set() # Session state
        self.selected_candidate = None
        self.top_candidate_limit = 10 

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.welcome_page = WelcomePage()
        self.login_page = LoginPage()
        self.criteria_page = CriteriaPage()
        self.processing_page = ProcessingPage()
        self.results_page = self._build_results_page()

        self.stack.addWidget(self.welcome_page)
        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.criteria_page)
        self.stack.addWidget(self.processing_page)
        self.stack.addWidget(self.results_page)

        # Connect Signals
        self.welcome_page.connect_clicked.connect(lambda: self.stack.setCurrentIndex(1))
        self.login_page.login_clicked.connect(self.handle_login)
        self.login_page.back_clicked.connect(lambda: self.stack.setCurrentIndex(0))
        self.criteria_page.start_analysis.connect(self.handle_analysis_start)
        self.criteria_page.change_creds_clicked.connect(self.handle_change_credentials)
        self.criteria_page.back_clicked.connect(lambda: self.stack.setCurrentIndex(1))

        self.processing_page.back_clicked.connect(self.handle_processing_cancel)
        self.results_back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(2))

        self._apply_styles()

    def handle_processing_cancel(self):
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.requestInterruption()
            self.worker_thread.quit()
            self.worker_thread.wait(2000)
        self.stack.setCurrentIndex(2)

    def _build_page_shell(self, eyebrow: str, title: str, subtitle: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 28)
        outer.setSpacing(0)

        # Global Brand Header
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(35, 30, 35, 10)
        brand_label = QLabel("NimbleHire")
        brand_label.setObjectName("brandLogo")
        header_layout.addWidget(brand_label)
        header_layout.addStretch()
        outer.addWidget(header)

        # Hero Section
        hero = QWidget()
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(40, 0, 40, 8)
        hero_layout.setSpacing(8)

        eyebrow_label = QLabel(eyebrow)
        eyebrow_label.setObjectName("eyebrow")
        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        title_label.setWordWrap(True)
        subtitle_label = QLabel(subtitle)
        subtitle_label.setWordWrap(True)
        subtitle_label.setObjectName("pageSubtitle")

        if eyebrow.strip():
            hero_layout.addWidget(eyebrow_label)
        hero_layout.addWidget(title_label)
        hero_layout.addWidget(subtitle_label)
        outer.addWidget(hero)

        content = QVBoxLayout()
        content.setSpacing(18)
        outer.addLayout(content)
        outer.addStretch()
        return page, content

    def _build_results_page(self) -> QWidget:
        page = QWidget()
        main_layout = QVBoxLayout(page)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Navbar
        navbar = QWidget()
        navbar.setFixedHeight(60)
        navbar.setObjectName("whiteNavbar")
        navbar.setStyleSheet("QWidget#whiteNavbar { background-color: #FFFFFF; border-bottom: 1px solid #E2E8F0; }")
        nav_layout = QHBoxLayout(navbar)
        nav_layout.setContentsMargins(25, 0, 25, 0)
        logo = QLabel('<span style="color: #1a2a1a;">Nimble</span><span style="color: #16A34A;">Hire</span>')
        logo.setStyleSheet("font-size: 20px; font-weight: 800;")
        nav_layout.addWidget(logo)
        nav_layout.addStretch()
        main_layout.addWidget(navbar)

        # Summary Header (Matches reference image)
        sum_header = QWidget()
        sum_header.setStyleSheet("background: transparent;")
        sum_layout = QVBoxLayout(sum_header)
        sum_layout.setContentsMargins(40, 30, 40, 10)
        sum_layout.setSpacing(4)
        
        self.sum_title = QLabel("✅ 0 applications processed")
        self.sum_title.setStyleSheet("color: #1e293b; font-size: 20px; font-weight: 700;")
        
        self.sum_matches = QLabel("🎯 0 strong matches identified.")
        self.sum_matches.setStyleSheet("color: #1e293b; font-size: 20px; font-weight: 700;")
        
        self.sum_subtitle = QLabel("Start with the top candidates below.")
        self.sum_subtitle.setStyleSheet("color: #64748b; font-size: 15px; margin-top: 8px;")
        
        sum_layout.addWidget(self.sum_title)
        sum_layout.addWidget(self.sum_matches)
        sum_layout.addWidget(self.sum_subtitle)
        main_layout.addWidget(sum_header)

        # Split Content
        content = QHBoxLayout()
        content.setContentsMargins(40, 10, 40, 40)
        content.setSpacing(24)

        # Left Column: List
        left_col = QVBoxLayout()
        left_col.setSpacing(16)
        
        tab_row = QHBoxLayout()
        self.top_tab = QPushButton("Top Candidates")
        self.all_tab = QPushButton("All Candidates")
        for btn in (self.top_tab, self.all_tab):
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton { background: transparent; border: none; font-size: 15px; font-weight: 700; color: #64748b; padding-bottom: 8px; }
                QPushButton:checked { color: #3B6FE8; border-bottom: 2.5px solid #3B6FE8; }
            """)
        self.top_tab.setChecked(True)
        tab_row.addWidget(self.top_tab)
        tab_row.addWidget(self.all_tab)
        tab_row.addStretch()
        left_col.addLayout(tab_row)

        self.card_scroll = QScrollArea()
        self.card_scroll.setWidgetResizable(True)
        self.card_scroll.setFrameShape(QFrame.NoFrame)
        self.card_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.card_scroll.setMinimumWidth(440)
        self.card_scroll.setStyleSheet("background: transparent;")
        
        self.card_container = QWidget()
        self.card_layout = QVBoxLayout(self.card_container)
        self.card_layout.setContentsMargins(0, 0, 10, 0)
        self.card_layout.setSpacing(12)
        self.card_layout.addStretch()
        
        self.card_scroll.setWidget(self.card_container)
        left_col.addWidget(self.card_scroll)
        content.addLayout(left_col, 4)

        # Right Column: Detail
        self.detail_panel = CandidateDetailPanel()
        content.addWidget(self.detail_panel, 6)

        main_layout.addLayout(content)

        # Footer Actions (Bottom Left)
        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(40, 10, 40, 40)
        
        self.results_back_btn = QPushButton("← Back to Setup")
        self.results_back_btn.setObjectName("secondaryButton")
        self.results_back_btn.setFixedSize(180, 44)
        self.results_back_btn.setCursor(Qt.PointingHandCursor)
        
        footer_layout.addWidget(self.results_back_btn)
        footer_layout.addStretch()
        
        self.send_reply_btn = QPushButton("📩 Send Reply to All")
        self.send_reply_btn.setFixedSize(200, 44)
        self.send_reply_btn.setCursor(Qt.PointingHandCursor)
        self.send_reply_btn.setStyleSheet("""
            QPushButton {
                background-color: #10B981; color: white; border-radius: 10px;
                font-size: 14px; font-weight: 700;
            }
            QPushButton:hover { background-color: #059669; }
            QPushButton:disabled { background-color: #D1D5DB; color: #9CA3AF; }
        """)
        self.send_reply_btn.clicked.connect(self.handle_send_replies)
        footer_layout.addWidget(self.send_reply_btn)
        
        main_layout.addWidget(footer)

        # Connections
        self.top_tab.clicked.connect(lambda: self.switch_results_tab("top"))
        self.all_tab.clicked.connect(lambda: self.switch_results_tab("all"))

        return page

    def switch_results_tab(self, mode):
        self.top_tab.setChecked(mode == "top")
        self.all_tab.setChecked(mode == "all")
        self.populate_results_view(mode)

    def _apply_styles(self) -> None:
        # Use a clean sans-serif font
        self.setFont(QFont("Segoe UI", 11))
        self.setStyleSheet("""
            * {
                font-family: 'Inter', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
            }
            QMainWindow, QWidget {
                background: #FDFAF4;
                color: #1F2937;
            }
            
            /* Main Content Cards - Pure White with subtle borders & large, rounded corners */
            QFrame#contentCard, QFrame#resultsCard, QFrame#authCard {
                background: #FFFFFF;
                border: 1px solid #EBE5D9;
                border-radius: 20px;
            }
            
            /* Title Block transparent */
            QFrame#titleBlock {
                background: transparent;
                border: none;
            }
            
            /* Secondary/Back Buttons - Premium Ghost Style */
            QPushButton#secondaryButton {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                color: #475569;
                border-radius: 12px;
                font-size: 14px;
                font-weight: 600;
                padding-left: 20px;
                padding-right: 20px;
            }
            QPushButton#secondaryButton:hover {
                background: #F8FAFC;
                border-color: #CBD5E1;
                color: #1E293B;
            }
            QPushButton#secondaryButton:pressed {
                background: #F1F5F9;
            }
            
            /* Typography Hierarchy */
            QLabel#eyebrow {
                color: #16A34A; /* Accent Green */
                font-size: 13px;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.1em;
            }
            QLabel#pageTitle {
                color: #1F2937;
                font-size: 34px;
                font-weight: 800;
            }
            QLabel#landingTitle {
                color: #111827;
                font-size: 42px;
                font-weight: 800;
                letter-spacing: 0.02em;
            }
            QLabel#landingSubtitle, QLabel#pageSubtitle, QLabel#helperText {
                color: #6B7280; /* Muted Secondary Text */
                font-size: 15px;
                line-height: 1.5;
            }
            QLabel#statusTitle, QLabel#sectionTitle {
                color: #1F2937;
                font-size: 20px;
                font-weight: 700;
            }
            QLabel#fieldLabel {
                color: #374151;
                font-size: 16px;
                font-weight: 800;
                margin-top: 12px;
            }
            QLabel {
                background: transparent;
            }
            
            QLabel#brandLogo {
                color: #1a2a3a;
                font-family: "Outfit", "Inter", sans-serif;
                font-size: 18px;
                font-weight: 800;
                letter-spacing: -0.02em;
            }
            
            /* Inputs & Tables */
            QLineEdit::placeholder {
                color: #9CA3AF;
                font-style: italic;
            }
            QLineEdit, QTableWidget, QSpinBox, QComboBox {
                background: #FFFFFF;
                border: 1.5px solid #EBE5D9;
                border-radius: 12px;
                padding: 10px 16px;
                selection-background-color: #DCFCE7;
                selection-color: #14532D;
                font-size: 15px;
            }
            
            QLineEdit:focus, QTableWidget:focus, QSpinBox:focus, QComboBox:focus {
                border: 2px solid #3B6FE8; /* Blue focus state */
            }
            
            QSpinBox::up-button, QSpinBox::down-button {
                background: transparent;
                width: 20px;
            }
            
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            
            QCheckBox::indicator {
                width: 20px;
                height: 20px;
                border-radius: 6px;
                border: 1.5px solid #EBE5D9;
                background: white;
            }
            QCheckBox::indicator:checked {
                background-color: #3B6FE8;
                border-color: #3B6FE8;
            }
            
            /* Progress Bar Styling inside Table */
            QProgressBar {
                background-color: #F3F4F6;
                border: none;
                border-radius: 6px;
                text-align: center;
                color: #1F2937;
                font-weight: bold;
                font-size: 13px;
            }
            QProgressBar::chunk {
                background-color: #16A34A;
                border-radius: 6px;
            }

            /* Buttons */
            QPushButton {
                background: #16A34A; /* Green Accent */
                color: #FFFFFF;
                border: none;
                border-radius: 12px;
                padding: 14px 24px;
                font-size: 15px;
                font-weight: 700;
            }
            QPushButton:hover {
                background: #15803D; /* Darker Green Hover */
            }
            QPushButton#secondaryButton {
                background: #F3F4F6;
                color: #374151;
                border: 1px solid #D1D5DB;
            }
            QPushButton#secondaryButton:hover {
                background: #E5E7EB;
            }
            
            /* Results Table Specifics */
            QHeaderView::section {
                background: #F9F6EE;
                color: #4B5563;
                border: none;
                border-bottom: 2px solid #EBE5D9;
                padding: 14px;
                font-size: 14px;
                font-weight: 700;
            }
            QTableWidget {
                border: 1px solid #EBE5D9;
                border-radius: 16px;
                gridline-color: #F9F6EE;
                background: #FFFFFF;
                alternate-background-color: #FDFAF4;
            }
            QTableWidget::item {
                padding: 12px;
            }
            """
        )

    def handle_login(self, email: str, password: str) -> None:
        if not email or not password:
            self.login_page.set_verifying(False, "Please enter both your Gmail address and App Password.")
            return

        # Start background verification
        self.login_page.set_verifying(True)
        
        self.auth_thread = QThread()
        self.auth_worker = GmailAuthWorker(email, password)
        self.auth_worker.moveToThread(self.auth_thread)
        
        self.auth_thread.started.connect(self.auth_worker.run)
        self.auth_worker.authenticated.connect(lambda: self.handle_auth_success(email, password))
        self.auth_worker.failed.connect(self.handle_auth_failure)
        
        # Cleanup
        self.auth_worker.authenticated.connect(self.auth_thread.quit)
        self.auth_worker.failed.connect(self.auth_thread.quit)
        self.auth_thread.finished.connect(self.auth_thread.deleteLater)
        self.auth_thread.start()

    def handle_auth_success(self, email, password):
        self.gmail_user = email
        self.app_password = password
        self.login_page.set_verifying(False)
        
        # Firebase: Log login
        log_login(email)
        
        self.stack.setCurrentIndex(2)

    def handle_auth_failure(self, error_msg):
        self.login_page.set_verifying(False, error_msg)

    def handle_analysis_start(self, config: dict) -> None:
        self.job_description_path = config["jd_path"]
        self.output_dir = config["output_path"]
        self.role_name = config["role_name"]
        self.subject_filter = config["subject_override"] or self.role_name
        self.scan_days = config["time_range"]
        self.top_candidate_limit = config["output_count"]
        self.attachment_filter = config.get("attachment_filter", False)
        self.send_reply = config.get("send_reply", False)
        self.reply_body = config.get("reply_body", "")
        
        # Reset and Move to Processing Page
        self.processing_page.reset()
        self.stack.setCurrentIndex(3)
        self.start_processing()

    def start_processing(self) -> None:
        self.stack.setCurrentIndex(3)

        self.worker_thread = QThread(self)
        self.worker = ProcessingWorker(
            self.gmail_user,
            self.app_password,
            self.job_description_path,
            self.output_dir,
            self.subject_filter,
            self.scan_days,
            attachments_only=self.attachment_filter,
        )
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        
        # UI Updates
        self.worker.progress.connect(self.processing_page.update_progress)
        
        self.worker.finished.connect(self.handle_processing_success)
        self.worker.failed.connect(self.handle_processing_error)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.finished.connect(self.worker.deleteLater)
        self.worker_thread.start()

    def handle_processing_success(self, result: dict) -> None:
        self.current_results = result.get("candidates", [])
        # Ensure descending order by score
        self.current_results.sort(key=lambda x: x.get("score", 0), reverse=True)
        
        strong_count = len([c for c in self.current_results if c.get('score', 0) >= 80])
        
        self.sum_title.setText(f"✅ {len(self.current_results)} applications processed")
        self.sum_matches.setText(f"🎯 {strong_count} strong matches identified.")
        self.populate_results_view("top")

        # Toggle reply button based on user selection
        self.send_reply_btn.setVisible(self.send_reply)

        # Auto-navigate to Results
        self.stack.setCurrentIndex(4)

    def handle_processing_error(self, message: str) -> None:
        self.current_results = []
        self.sum_title.setText("Processing failed")
        self.sum_subtitle.setText(message)
        QMessageBox.critical(self, "Processing failed", message)

    def populate_results_view(self, mode="top"):
        # Clear all existing cards and spacers
        while self.card_layout.count():
            item = self.card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            # If it's a spacer/stretch, it's already removed by takeAt(0)
        
        candidates_to_show = self.current_results
        if mode == "top":
            candidates_to_show = self.current_results[:self.top_candidate_limit]
            
        for candidate in candidates_to_show:
            is_sh = candidate['sender_email'] in self.shortlisted_emails
            card = CandidateCard(candidate, is_sh)
            card.clicked.connect(self.select_candidate)
            card.view_details_clicked.connect(self.select_candidate)
            card.shortlist_changed.connect(self.update_shortlist)
            self.card_layout.addWidget(card)
        
        # Re-add the stretch at the end to keep cards at the top
        self.card_layout.addStretch()

    def highlight_candidate(self, candidate):
        # Update selection look only
        for i in range(self.card_layout.count()):
            w = self.card_layout.itemAt(i).widget()
            if isinstance(w, CandidateCard):
                is_sel = (w.candidate['sender_email'] == candidate['sender_email'])
                w.setProperty("selected", is_sel)
                w.update_style()

    def select_candidate(self, candidate):
        self.highlight_candidate(candidate)
        self.detail_panel.display_candidate(candidate)

    def update_shortlist(self, email, is_sh):
        if is_sh: self.shortlisted_emails.add(email)
        else: self.shortlisted_emails.discard(email)


    def handle_change_credentials(self):
        self.login_page.clear_form()
        self.stack.setCurrentIndex(1)

    def handle_send_replies(self):
        """Send reply emails to all candidates currently shown in results."""
        if not self.current_results:
            QMessageBox.warning(self, "No Candidates", "No candidates to send replies to.")
            return

        # Load reply template
        template_path = Path(self.output_dir) / "reply_template.txt"
        if template_path.exists():
            reply_body = template_path.read_text(encoding="utf-8")
        elif hasattr(self, 'reply_body') and self.reply_body:
            reply_body = self.reply_body
        else:
            QMessageBox.warning(self, "No Template", 
                "No reply template found. Please enable 'Send reply email' on the setup page and write your template first.")
            return

        # Confirm with user
        count = len(self.current_results)
        reply = QMessageBox.question(
            self, "Confirm Send",
            f"Send reply email to {count} candidate(s)?\n\nSubject: Re: {self.role_name}\n\nPreview:\n{reply_body[:150]}...",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        # Disable button during send
        self.send_reply_btn.setEnabled(False)
        self.send_reply_btn.setText("📩 Sending...")

        # Launch ReplyWorker in background thread
        self.reply_thread = QThread(self)
        self.reply_worker = ReplyWorker(
            self.gmail_user,
            self.app_password,
            self.current_results,
            self.role_name,
            reply_body
        )
        self.reply_worker.moveToThread(self.reply_thread)
        self.reply_thread.started.connect(self.reply_worker.run)
        self.reply_worker.progress.connect(self._on_reply_progress)
        self.reply_worker.finished.connect(self._on_reply_finished)
        self.reply_worker.failed.connect(self._on_reply_failed)
        self.reply_worker.finished.connect(self.reply_thread.quit)
        self.reply_worker.failed.connect(self.reply_thread.quit)
        self.reply_thread.finished.connect(self.reply_worker.deleteLater)
        self.reply_thread.start()

    def _on_reply_progress(self, data):
        status = data.get("status", "")
        self.send_reply_btn.setText(f"📩 {status}")

    def _on_reply_finished(self, result):
        sent = result.get("sent", 0)
        failed = result.get("failed", 0)
        self.send_reply_btn.setEnabled(True)
        self.send_reply_btn.setText("📩 Send Reply to All")
        
        msg = f"✅ Successfully sent {sent} reply email(s)."
        if failed:
            errors = result.get("errors", [])
            msg += f"\n\n⚠️ {failed} email(s) failed:\n" + "\n".join(errors[:5])
        QMessageBox.information(self, "Replies Sent", msg)

    def _on_reply_failed(self, error_msg):
        self.send_reply_btn.setEnabled(True)
        self.send_reply_btn.setText("📩 Send Reply to All")
        QMessageBox.critical(self, "Send Failed", f"Failed to send replies:\n\n{error_msg}")

GLOBAL_STYLE = """
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 8px;
    margin: 0px 0px 0px 0px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    border: none;
    background: transparent;
    height: 8px;
    margin: 0px 0px 0px 0px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #CBD5E1;
    min-width: 30px;
    border-radius: 4px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    border: none;
    background: none;
    width: 0px;
}
"""

def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet(GLOBAL_STYLE)
    
    # Initialize Firebase silenty
    init_firebase()
    
    window = HiringAutomationWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
