import sys
import requests
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

API_URL = "https://apppinstall.com/api/apps.json"


class FetchWorker(QThread):
    loaded = Signal(list, str)

    def run(self):
        try:
            resp = requests.get(API_URL, timeout=8)
            resp.raise_for_status()
            data = resp.json()
            items = data if isinstance(data, list) else data.get("items", [])
            self.loaded.emit(items, "apppinstall.com API dan yuklandi")
        except Exception as e:
            # API hali tayyor bo'lmasa, vaqtinchalik lokal ro'yxat ko'rsatiladi
            fallback = [
                {"name": "ApppInstall AI Assistant", "version": "1.0.0"},
                {"name": "Telegram Notifier", "version": "1.0.0"},
                {"name": "Smart Road Monitor", "version": "0.9.0"},
            ]
            self.loaded.emit(fallback, f"Lokal rejim (API xatosi: {e})")


class ApppInstallWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ApppInstall Native")
        self.resize(640, 420)
        self.all_items = []

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        top_bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Ilova yoki modul qidirish...")
        self.search_input.textChanged.connect(self.filter_list)

        self.refresh_btn = QPushButton("Yangilash")
        self.refresh_btn.clicked.connect(self.load_data)

        top_bar.addWidget(self.search_input)
        top_bar.addWidget(self.refresh_btn)
        layout.addLayout(top_bar)

        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        self.status_label = QLabel("Tayyor")
        self.status_label.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.status_label)

        self.load_data()

    def load_data(self):
        self.refresh_btn.setEnabled(False)
        self.status_label.setText("Yuklanmoqda...")
        self.worker = FetchWorker()
        self.worker.loaded.connect(self.on_loaded)
        self.worker.start()

    def on_loaded(self, items, status_text):
        self.all_items = items
        self.status_label.setText(status_text)
        self.refresh_btn.setEnabled(True)
        self.filter_list()

    def filter_list(self):
        query = self.search_input.text().strip().lower()
        self.list_widget.clear()
        for item in self.all_items:
            name = str(item.get("name", "Nomsiz"))
            ver = str(item.get("version", ""))
            line = f"{name}  (v{ver})" if ver else name
            if not query or query in line.lower():
                self.list_widget.addItem(line)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = ApppInstallWindow()
    win.show()
    sys.exit(app.exec())
