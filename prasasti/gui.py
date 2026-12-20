from functools import partial
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QMainWindow, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from .desktop_widgets import IMAGE_FILTER, ImageJob, ImageView, preview_panel, save_png_path
from .image_io import read_rgb, write_images
from .pipeline import Enhancement, enhance_inscription


STYLE = """
QMainWindow { background: #f4f0e8; }
QLabel { color: #292720; font-size: 13px; }
QLabel#title { font-size: 27px; font-weight: 700; }
QLabel#sectionTitle { font-size: 14px; font-weight: 650; }
QLabel#muted { color: #62594c; }
QFrame#panel { background: #fffdf8; border: 1px solid #ded6c8; border-radius: 12px; }
QPushButton, QComboBox, QSpinBox, QDoubleSpinBox {
    background: #fffdf8; color: #292720; border: 1px solid #c9beac;
    border-radius: 6px; min-height: 25px; padding: 3px 9px; font-size: 13px;
}
QPushButton { font-weight: 600; }
QPushButton:hover { background: #f3eadb; }
QPushButton#primary { background: #754427; color: white; border-color: #754427; }
QPushButton#primary:hover { background: #62371e; }
QPushButton:disabled, QPushButton#primary:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    background: #f2eee7; color: #70685c; border-color: #e3dbcf;
}
QPushButton:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: #975b36; }
"""


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Keterbacaan Prasasti")
        self.resize(1140, 720)
        self.setMinimumSize(820, 530)
        self.setStyleSheet(STYLE)
        self.source: Path | None = None
        self.pixels: NDArray[np.uint8] | None = None
        self.result: Enhancement | None = None
        self.job: ImageJob | None = None
        self.closing = False

        self.original = ImageView("Pilih foto prasasti")
        self.preview = ImageView("Hasil pengolahan akan tampil di sini")
        self.stage = QComboBox()
        self.stage.setAccessibleName("Tahap pratinjau")
        for label, value in (("Hasil akhir", "image"), ("Grayscale", "grayscale"), ("CLAHE", "contrast")):
            self.stage.addItem(label, value)
        self.stage.currentIndexChanged.connect(self._show_result)
        self.stage.setEnabled(False)

        self.open_button = QPushButton("Buka foto…")
        self.open_button.setObjectName("primary")
        self.open_button.setShortcut(QKeySequence(QKeySequence.StandardKey.Open))
        self.open_button.clicked.connect(self._open_photo)
        self.save_button = QPushButton("Simpan PNG…")
        self.save_button.setShortcut(QKeySequence(QKeySequence.StandardKey.Save))
        self.save_button.setToolTip("Simpan tahap yang sedang ditampilkan dalam resolusi penuh")
        self.save_button.clicked.connect(self._save_photo)
        self.save_button.setEnabled(False)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(20, 14, 20, 12)
        layout.setSpacing(12)
        header = QHBoxLayout()
        title = QLabel("Keterbacaan Prasasti")
        title.setObjectName("title")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self.open_button)
        header.addWidget(self.save_button)
        layout.addLayout(header)

        workspace = QHBoxLayout()
        workspace.setSpacing(12)
        self.settings = self._settings_panel()
        workspace.addWidget(self.settings)
        workspace.addWidget(preview_panel(self.original, "Foto asli"), 1)
        workspace.addWidget(preview_panel(self.preview, self.stage), 1)
        layout.addLayout(workspace, 1)
        self.status = QLabel("Buka foto untuk mulai.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setCentralWidget(root)

    def _settings_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(238)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)
        heading = QLabel("Pengaturan")
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)

        self.polarity = QComboBox()
        self.polarity.addItem("Keduanya", "both")
        self.polarity.addItem("Gelap", "dark")
        self.polarity.addItem("Terang", "bright")
        self.clip_limit = QDoubleSpinBox()
        self.clip_limit.setRange(0.1, 100.0)
        self.clip_limit.setSingleStep(0.1)
        self.clip_limit.setValue(2.0)
        self.tile_grid = QSpinBox()
        self.tile_grid.setRange(1, 64)
        self.tile_grid.setValue(8)
        self.kernel = QSpinBox()
        self.kernel.setRange(3, 255)
        self.kernel.setSingleStep(2)
        self.kernel.setValue(15)
        self.kernel.setToolTip("Ukuran ganjil dalam piksel")
        self.strength = QDoubleSpinBox()
        self.strength.setRange(0, 4)
        self.strength.setSingleStep(0.1)
        self.strength.setValue(0.8)
        self.strength.setToolTip("Nilai 0 menghasilkan citra CLAHE saja")

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.addRow("Polaritas guratan", self.polarity)
        form.addRow("Batas klip CLAHE", self.clip_limit)
        form.addRow("Petak per sumbu", self.tile_grid)
        form.addRow("Ukuran kernel", self.kernel)
        form.addRow("Bobot morfologi", self.strength)
        layout.addLayout(form)
        self.apply = QPushButton("Terapkan")
        self.apply.setObjectName("primary")
        self.apply.clicked.connect(self._process)
        layout.addWidget(self.apply)
        layout.addStretch(1)
        self.source_label = QLabel()
        self.source_label.setObjectName("muted")
        self.source_label.setTextFormat(Qt.TextFormat.PlainText)
        self.source_label.setWordWrap(True)
        layout.addWidget(self.source_label)

        self.polarity.currentIndexChanged.connect(self._settings_changed)
        for control in (self.clip_limit, self.tile_grid, self.kernel, self.strength):
            control.valueChanged.connect(self._settings_changed)
        panel.setEnabled(False)
        return panel

    def _open_photo(self) -> None:
        directory = str(self.source.parent) if self.source is not None else ""
        name, _ = QFileDialog.getOpenFileName(self, "Buka foto prasasti", directory, IMAGE_FILTER)
        if not name:
            return
        source = Path(name)
        try:
            pixels = read_rgb(source)
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            self._set_status(str(error), error=True)
            return
        self.source = source
        self.pixels = pixels
        self.result = None
        height, width = pixels.shape[:2]
        self.source_label.setText(f"{source.name}\n{width} × {height} piksel")
        self.original.set_image(pixels)
        self.preview.set_image(None)
        self.stage.setCurrentIndex(0)
        self._process()

    def _settings_changed(self) -> None:
        self.save_button.setEnabled(False)
        self._set_status("Pengaturan berubah. Pilih Terapkan untuk memperbarui hasil.")

    def _process(self) -> None:
        if self.pixels is None or self.job is not None:
            return
        work = partial(
            enhance_inscription,
            self.pixels,
            clip_limit=self.clip_limit.value(),
            tile_grid=self.tile_grid.value(),
            kernel_size=self.kernel.value(),
            strength=self.strength.value(),
            polarity=self.polarity.currentData(),
        )
        self.result = None
        self.open_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.settings.setEnabled(False)
        self.stage.setEnabled(False)
        self._set_status("Memproses foto…")
        self.job = ImageJob(work, self)
        self.job.finished.connect(self._finish)
        self.job.start()

    def _finish(self) -> None:
        job = self.job
        self.job = None
        self.result = job.result
        problem = job.error
        job.deleteLater()
        if self.closing:
            self.close()
            return
        self.open_button.setEnabled(True)
        self.settings.setEnabled(True)
        self.stage.setEnabled(self.result is not None)
        self.save_button.setEnabled(self.result is not None)
        self._show_result()
        if problem is not None:
            self._set_status(str(problem), error=True)

    def _show_result(self) -> None:
        if self.result is None:
            self.preview.set_image(None)
            return
        pixels = getattr(self.result, self.stage.currentData())
        self.preview.set_image(pixels, keep_view=True)
        if self.save_button.isEnabled():
            height, width = pixels.shape[:2]
            self._set_status(f"{self.stage.currentText()} · {width} × {height} piksel")

    def _save_photo(self) -> None:
        if self.source is None or self.result is None or not self.save_button.isEnabled():
            return
        stage = self.stage.currentData()
        suffix = {"image": "prasasti", "grayscale": "grayscale", "contrast": "clahe"}[stage]
        try:
            path = save_png_path(self, self.source.with_name(f"{self.source.stem}-{suffix}.png"))
            if path is None:
                return
            write_images(self.source, [(path, getattr(self.result, stage))])
        except (OSError, ValueError) as error:
            self._set_status(str(error), error=True)
            return
        self._set_status(f"Tersimpan di {path}")

    def _set_status(self, text: str, *, error: bool = False) -> None:
        self.status.setStyleSheet("color: #9a281e;" if error else "color: #62594c;")
        self.status.setText(text)

    def closeEvent(self, event) -> None:
        if self.job is not None:
            self.closing = True
            self._set_status("Menutup setelah pengolahan selesai…")
            event.ignore()
            return
        super().closeEvent(event)


def main() -> int:
    app = QApplication([])
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()
