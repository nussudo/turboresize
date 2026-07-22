import os
import sys
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QListWidget, QRadioButton,
    QButtonGroup, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFileDialog, QMessageBox
)

PERCENTS = list(range(95, 0, -5))
IMAGE_EXTS = (".png", ".jpg", ".jpeg")


class TurboResize(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Turbo Resize")
        self.folder = None
        self.setAcceptDrops(True)

        self.load_btn = QPushButton("Load folder")
        self.load_btn.clicked.connect(self.load_folder)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self.clear_list)

        self.file_list = QListWidget()
        self.file_list.setAcceptDrops(True)
        self.file_list.currentRowChanged.connect(self.show_preview)

        self.preview = QLabel("No preview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedSize(300, 300)
        self.preview.setStyleSheet("border: 1px solid gray;")

        self.radio_group = QButtonGroup(self)
        radio_layout = QGridLayout()
        columns = 3
        for i, p in enumerate(PERCENTS):
            rb = QRadioButton(f"{p}%")
            if i == 0:
                rb.setChecked(True)
            self.radio_group.addButton(rb, p)
            radio_layout.addWidget(rb, i // columns, i % columns)

        self.confirm_btn = QPushButton("Confirm")
        self.confirm_btn.clicked.connect(self.confirm_resize)

        load_row = QHBoxLayout()
        load_row.addWidget(self.load_btn)
        load_row.addWidget(self.clear_btn)

        left_layout = QVBoxLayout()
        left_layout.addLayout(load_row)
        left_layout.addWidget(self.file_list)

        right_layout = QVBoxLayout()
        right_layout.addWidget(self.preview)
        right_layout.addLayout(radio_layout)
        right_layout.addWidget(self.confirm_btn)

        main_layout = QHBoxLayout()
        main_layout.addLayout(left_layout, 2)
        main_layout.addLayout(right_layout, 1)
        self.setLayout(main_layout)

    def load_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder")
        if not folder:
            return
        self.folder = folder
        self.file_list.clear()
        for name in sorted(os.listdir(folder)):
            if name.lower().endswith(IMAGE_EXTS):
                self.file_list.addItem(name)
        if self.file_list.count() > 0:
            self.file_list.setCurrentRow(0)

    def clear_list(self):
        self.file_list.clear()
        self.folder = None
        self.preview.setText("No preview")
        self.preview.setPixmap(QPixmap())

    def show_preview(self, row):
        if row < 0:
            self.preview.setText("No preview")
            self.preview.setPixmap(QPixmap())
            return
        item = self.file_list.item(row)
        path = self._resolve_path(item.text())
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                self.preview.setPixmap(
                    pixmap.scaled(self.preview.width(), self.preview.height(),
                                  Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )

    def _resolve_path(self, name_or_path):
        if os.path.isabs(name_or_path) and os.path.exists(name_or_path):
            return name_or_path
        if self.folder:
            return os.path.join(self.folder, name_or_path)
        return None

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(IMAGE_EXTS):
                if not self.folder:
                    self.folder = os.path.dirname(path)
                self.file_list.addItem(path)
        if self.file_list.count() > 0 and self.file_list.currentRow() < 0:
            self.file_list.setCurrentRow(0)

    def confirm_resize(self):
        if self.file_list.count() == 0:
            QMessageBox.warning(self, "Turbo Resize", "No images loaded.")
            return
        if not self.folder:
            QMessageBox.warning(self, "Turbo Resize", "No folder selected.")
            return

        percent = self.radio_group.checkedId()
        scale = percent / 100.0
        output_dir = os.path.join(self.folder, "output", f"{percent}%")
        os.makedirs(output_dir, exist_ok=True)

        errors = []
        for i in range(self.file_list.count()):
            name = self.file_list.item(i).text()
            src_path = self._resolve_path(name)
            base_name = os.path.basename(name)
            try:
                with Image.open(src_path) as img:
                    new_w = max(1, round(img.width * scale))
                    new_h = max(1, round(img.height * scale))
                    resized = img.resize((new_w, new_h), Image.LANCZOS)
                    resized.save(os.path.join(output_dir, base_name))
            except Exception as e:
                errors.append(f"{base_name}: {e}")
            QApplication.processEvents()

        if errors:
            QMessageBox.warning(self, "Turbo Resize", "Some files failed:\n" + "\n".join(errors))
        else:
            QMessageBox.information(self, "Turbo Resize", f"Done. Saved to:\n{output_dir}")


def main():
    app = QApplication(sys.argv)
    win = TurboResize()
    win.resize(700, 450)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
