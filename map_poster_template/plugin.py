from pathlib import Path

from qgis.core import QgsProject
from qgis.PyQt.QtGui import QIcon

try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction

from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from .poster import create_poster


class PosterDialog(QDialog):
    def __init__(self, parent, has_layers):
        super().__init__(parent)
        self.setWindowTitle("Create Map Poster")
        self.setMinimumWidth(420)

        self.title = QLineEdit()
        self.title.setPlaceholderText("e.g. DAR ES SALAAM")
        self.subtitle = QLineEdit()
        self.subtitle.setPlaceholderText("Optional, for the full-page design")
        self.paper = QComboBox()
        self.paper.addItems(["A3", "A2"])
        self.design = QComboBox()
        self.design.addItem("Circular map", "circle")
        self.design.addItem("Full-page map", "full")
        self.source = QComboBox()
        self.source.addItem("Visible map layers", None)
        self.source.addItem("OpenFreeMap · Gold", "Gold")
        self.source.addItem("OpenFreeMap · Green", "Green")
        self.source.setCurrentIndex(0 if has_layers else 1)
        self.coordinates = QCheckBox("Show map center coordinates")
        self.coordinates.setChecked(True)

        form = QFormLayout()
        form.addRow("Title", self.title)
        form.addRow("Subtitle", self.subtitle)
        form.addRow("Paper size", self.paper)
        form.addRow("Design", self.design)
        form.addRow("Map source", self.source)
        form.addRow("", self.coordinates)

        hint = QLabel(
            "The poster uses the area currently visible in the QGIS map canvas. "
            "OpenFreeMap requires an internet connection."
        )
        hint.setWordWrap(True)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        create = buttons.addButton(
            "Create Layout", QDialogButtonBox.ButtonRole.AcceptRole
        )
        create.setEnabled(False)
        create.setDefault(True)
        self.title.textChanged.connect(
            lambda value: create.setEnabled(bool(value.strip()) and "[%" not in value)
        )
        self.design.currentIndexChanged.connect(self.update_subtitle)
        self.update_subtitle()
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.title.setFocus()

    def update_subtitle(self):
        self.subtitle.setEnabled(self.design.currentData() == "full")


class MapPosterPlugin:
    menu = "&Map Poster Template"

    def __init__(self, iface):
        self.iface = iface
        self.action = None

    def initGui(self):
        icon = QIcon(str(Path(__file__).with_name("icon.svg")))
        self.action = QAction(icon, "Create Map Poster…", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToMenu(self.menu, self.action)
        self.iface.addToolBarIcon(self.action)

    def unload(self):
        self.iface.removePluginMenu(self.menu, self.action)
        self.iface.removeToolBarIcon(self.action)
        self.action.deleteLater()
        self.action = None

    def run(self):
        canvas = self.iface.mapCanvas()
        dialog = PosterDialog(self.iface.mainWindow(), bool(canvas.layers()))
        while dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                layout = create_poster(
                    project=QgsProject.instance(),
                    extent=canvas.extent(),
                    crs=canvas.mapSettings().destinationCrs(),
                    visible_layers=canvas.layers(),
                    title=dialog.title.text().strip(),
                    subtitle=dialog.subtitle.text().strip(),
                    paper=dialog.paper.currentText(),
                    design=dialog.design.currentData(),
                    theme=dialog.source.currentData(),
                    show_coordinates=dialog.coordinates.isChecked(),
                )
            except (OSError, ValueError, RuntimeError) as error:
                QMessageBox.warning(dialog, "Map Poster Template", str(error))
            else:
                self.iface.openLayoutDesigner(layout)
                break
