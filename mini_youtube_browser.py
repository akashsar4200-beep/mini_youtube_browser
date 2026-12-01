"""
Mini YouTube Browser (Always-on-Top Picture-in-Picture Style PC Browser)
------------------------------------------------------------------------
A lightweight, always-on-top mini web browser designed to stay compact and fixed
in a corner of your screen so you can watch YouTube videos while working.

Requirements:
    pip install PyQt6 PyQt6-WebEngine

Run:
    python mini_youtube_browser.py
"""

import os
import sys
from urllib.parse import quote_plus

try:
    from PyQt6.QtCore import QPoint, QSettings, QSize, Qt, QUrl
    from PyQt6.QtGui import QKeySequence, QShortcut
    from PyQt6.QtWebEngineCore import (
        QWebEnginePage,
        QWebEngineProfile,
        QWebEngineSettings,
    )
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWidgets import (
        QApplication,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QPushButton,
        QSlider,
        QVBoxLayout,
        QWidget,
    )
except ImportError:
    print(
        "Error: PyQt6 and PyQt6-WebEngine are required.\n"
        "Install them by running:\n"
        "    pip install PyQt6 PyQt6-WebEngine"
    )
    sys.exit(1)


YOUTUBE_HOME = "https://www.youtube.com"

DARK_STYLESHEET = """
QMainWindow, QWidget#centralWidget {
    background-color: #141416;
    color: #f1f1f3;
}
QWidget#topBar {
    background-color: #1e1e22;
    border-bottom: 1px solid #2e2e34;
}
QPushButton {
    background-color: #2a2a30;
    color: #e8e8ec;
    border: 1px solid #383842;
    border-radius: 5px;
    padding: 3px 7px;
    font-size: 12px;
    min-height: 22px;
}
QPushButton:hover {
    background-color: #3a3a44;
}
QPushButton:checked {
    background-color: #c62828;
    border-color: #e53935;
    color: #ffffff;
}
QLineEdit {
    background-color: #121214;
    color: #f1f1f3;
    border: 1px solid #383842;
    border-radius: 5px;
    padding: 3px 8px;
    font-size: 12px;
    min-height: 22px;
}
QLineEdit:focus {
    border-color: #e53935;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #383842;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #e53935;
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}
QLabel {
    color: #b0b0ba;
    font-size: 11px;
}
"""


class MiniBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("MiniYouTubeBrowser", "WindowPrefs")
        self.always_on_top = True
        self.bar_visible = True

        self.setWindowTitle("Mini YouTube Browser")
        self.setMinimumSize(300, 190)
        self.setStyleSheet(DARK_STYLESHEET)

        # Keep window always on top by default
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        self._build_ui()
        self._setup_shortcuts()
        self._restore_geometry()

        # Load last URL or YouTube home
        last_url = self.settings.value("last_url", YOUTUBE_HOME)
        self.webview.setUrl(QUrl(last_url))

    def _build_ui(self):
        central = QWidget(self)
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Compact Top Control Bar
        self.top_bar = QWidget(self)
        self.top_bar.setObjectName("topBar")
        bar_layout = QHBoxLayout(self.top_bar)
        bar_layout.setContentsMargins(6, 5, 6, 5)
        bar_layout.setSpacing(4)

        self.btn_back = QPushButton("◀")
        self.btn_back.setToolTip("Back (Alt+Left)")
        self.btn_back.setFixedWidth(28)

        self.btn_forward = QPushButton("▶")
        self.btn_forward.setToolTip("Forward (Alt+Right)")
        self.btn_forward.setFixedWidth(28)

        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Reload (F5)")
        self.btn_reload.setFixedWidth(28)

        self.btn_yt = QPushButton("YT")
        self.btn_yt.setToolTip("YouTube Home")
        self.btn_yt.setFixedWidth(32)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("URL বা YouTube-এ সার্চ লিখুন...")

        self.btn_pin = QPushButton("📌")
        self.btn_pin.setCheckable(True)
        self.btn_pin.setChecked(True)
        self.btn_pin.setToolTip("Always on Top (Pin/Unpin)")
        self.btn_pin.setFixedWidth(30)

        self.btn_corner = QPushButton("↘")
        self.btn_corner.setToolTip("Snap to Bottom-Right Corner")
        self.btn_corner.setFixedWidth(28)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(40, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setFixedWidth(55)
        self.opacity_slider.setToolTip("Window Opacity (40% - 100%)")

        self.btn_hide_bar = QPushButton("▲")
        self.btn_hide_bar.setToolTip("Hide Toolbar (Ctrl+H to toggle)")
        self.btn_hide_bar.setFixedWidth(28)

        for widget in (
            self.btn_back,
            self.btn_forward,
            self.btn_reload,
            self.btn_yt,
            self.url_input,
            self.btn_pin,
            self.btn_corner,
            self.opacity_slider,
            self.btn_hide_bar,
        ):
            bar_layout.addWidget(widget)

        root_layout.addWidget(self.top_bar)

        # Persistent WebEngine Profile (remembers login, theme, and cookies)
        storage_dir = os.path.join(os.path.expanduser("~"), ".mini_youtube_browser")
        os.makedirs(storage_dir, exist_ok=True)

        self.profile = QWebEngineProfile("MiniYouTubeProfile", self)
        self.profile.setPersistentStoragePath(storage_dir)
        self.profile.setCachePath(os.path.join(storage_dir, "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies
        )

        self.webview = QWebEngineView(self)
        self.page = QWebEnginePage(self.profile, self.webview)
        self.webview.setPage(self.page)

        web_settings = self.webview.settings()
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True
        )
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False
        )
        web_settings.setAttribute(
            QWebEngineSettings.WebAttribute.PluginsEnabled, True
        )

        root_layout.addWidget(self.webview, stretch=1)

        # Connect signals
        self.btn_back.clicked.connect(self.webview.back)
        self.btn_forward.clicked.connect(self.webview.forward)
        self.btn_reload.clicked.connect(self.webview.reload)
        self.btn_yt.clicked.connect(lambda: self.webview.setUrl(QUrl(YOUTUBE_HOME)))
        self.url_input.returnPressed.connect(self._navigate_from_bar)
        self.btn_pin.toggled.connect(self._toggle_always_on_top)
        self.btn_corner.clicked.connect(self._snap_bottom_right)
        self.opacity_slider.valueChanged.connect(
            lambda val: self.setWindowOpacity(val / 100.0)
        )
        self.btn_hide_bar.clicked.connect(self._toggle_toolbar)

        self.webview.urlChanged.connect(self._on_url_changed)
        self.webview.titleChanged.connect(self._on_title_changed)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+H"), self, activated=self._toggle_toolbar)
        QShortcut(QKeySequence("Ctrl+L"), self, activated=self._focus_url_bar)
        QShortcut(QKeySequence("F5"), self, activated=self.webview.reload)
        QShortcut(QKeySequence("Alt+Left"), self, activated=self.webview.back)
        QShortcut(QKeySequence("Alt+Right"), self, activated=self.webview.forward)

    def _navigate_from_bar(self):
        text = self.url_input.text().strip()
        if not text:
            return
        if " " not in text and ("." in text or text.startswith(("http://", "https://"))):
            if not text.startswith(("http://", "https://")):
                text = "https://" + text
            url = QUrl(text)
        else:
            # Treat plain text as a YouTube search query
            url = QUrl(f"https://www.youtube.com/results?search_query={quote_plus(text)}")
        self.webview.setUrl(url)

    def _on_url_changed(self, qurl: QUrl):
        url_str = qurl.toString()
        self.url_input.setText(url_str)
        self.url_input.setCursorPosition(0)

    def _on_title_changed(self, title: str):
        short_title = (title[:38] + "...") if len(title) > 40 else title
        self.setWindowTitle(short_title or "Mini YouTube Browser")

    def _toggle_always_on_top(self, enabled: bool):
        self.always_on_top = enabled
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        self.show()

    def _toggle_toolbar(self):
        self.bar_visible = not self.bar_visible
        self.top_bar.setVisible(self.bar_visible)

    def _focus_url_bar(self):
        if not self.bar_visible:
            self._toggle_toolbar()
        self.url_input.setFocus()
        self.url_input.selectAll()

    def _snap_bottom_right(self):
        screen = QApplication.primaryScreen()
        if not screen:
            return
        avail = screen.availableGeometry()
        margin = 16
        x = avail.right() - self.width() - margin
        y = avail.bottom() - self.height() - margin
        self.move(max(avail.left(), x), max(avail.top(), y))

    def _restore_geometry(self):
        saved_size = self.settings.value("size", QSize(440, 280))
        saved_pos = self.settings.value("pos", None)
        if isinstance(saved_size, QSize):
            self.resize(saved_size)
        else:
            self.resize(440, 280)

        if isinstance(saved_pos, QPoint):
            self.move(saved_pos)
        else:
            self._snap_bottom_right()

    def closeEvent(self, event):
        self.settings.setValue("size", self.size())
        self.settings.setValue("pos", self.pos())
        self.settings.setValue("last_url", self.webview.url().toString())
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Mini YouTube Browser")
    window = MiniBrowser()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
