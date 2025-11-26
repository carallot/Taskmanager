# GestioTasques/ui/rich_text_edit.py
from pathlib import Path
from PySide6.QtWidgets import QTextEdit, QApplication
from PySide6.QtCore import QUrl
from PySide6.QtGui import QImage


class RichTextEdit(QTextEdit):
    """
    QTextEdit que accepta rich text i quan s'enganxa una imatge del portapapers
    la desa en un directori i insereix una etiqueta <img>.
    """

    def __init__(self, attachments_dir: str | None = None, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(True)
        self.attachments_dir = attachments_dir  # on guardarem les imatges

    def set_attachments_dir(self, path: str | None):
        self.attachments_dir = path

    def insertFromMimeData(self, source):
        """
        Aquí interceptem l'enganxat. Si hi ha imatge → guardem i inserim.
        Si no, fem el comportament normal.
        """
        if source.hasImage():
            img = source.imageData()
            if isinstance(img, QImage):
                target_dir = None
                if self.attachments_dir:
                    target_dir = Path(self.attachments_dir)
                else:
                    target_dir = Path.cwd() / "pasted"
                target_dir.mkdir(parents=True, exist_ok=True)

                # nom únic
                i = 1
                out_path = target_dir / "clipboard_image.png"
                while out_path.exists():
                    out_path = target_dir / f"clipboard_image_{i}.png"
                    i += 1

                img.save(str(out_path), "PNG")

                # inserim la imatge al text com a ruta local
                cursor = self.textCursor()
                cursor.insertHtml(f'<img src="{out_path.as_posix()}" />')
                return
        # si no hi ha imatge, fem el normal
        super().insertFromMimeData(source)
