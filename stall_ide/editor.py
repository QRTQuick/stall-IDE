from PyQt5.QtWidgets import QWidget, QVBoxLayout, QFileDialog, QMessageBox
from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QColor, QFont
from PyQt5.Qsci import QsciScintilla, QsciLexerPython

class PythonEditor(QsciScintilla):
    modificationChanged = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_path = None
        self.is_modified = False

        # Set up the Python lexer
        self.lexer = QsciLexerPython()
        self.lexer.setDefaultFont(QFont("Consolas", 11))
        self.setLexer(self.lexer)

        # Editor features
        self.setUtf8(True)
        self.setIndentationsUseTabs(False)
        self.setIndentationWidth(4)
        self.setTabWidth(4)
        self.setIndentationGuides(True)
        
        # Margin 0 is used for line numbers
        fontmetrics = self.fontMetrics()
        self.setMarginsFont(self.font())
        self.setMarginWidth(0, fontmetrics.width("00000") + 6)
        self.setMarginLineNumbers(0, True)
        self.setMarginsBackgroundColor(QColor("#2d2d2d"))
        self.setMarginsForegroundColor(QColor("#cccccc"))
        
        # Brace matching
        self.setBraceMatching(QsciScintilla.SloppyBraceMatch)

        # Auto completion
        self.setAutoCompletionSource(QsciScintilla.AcsAll)
        self.setAutoCompletionThreshold(2)

        # Caret
        self.setCaretForegroundColor(QColor("#ffffff"))
        self.setCaretLineVisible(True)
        self.setCaretLineBackgroundColor(QColor("#2c313a"))

        # Colors
        self.setPaper(QColor("#1e1e1e"))
        self.setColor(QColor("#d4d4d4"))
        self.lexer.setPaper(QColor("#1e1e1e"))
        
        # Track modifications
        self.textChanged.connect(self.on_text_changed)

    def on_text_changed(self):
        if not self.is_modified:
            self.is_modified = True
            self.modificationChanged.emit(True)

    def load_file(self, path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                self.setText(f.read())
            self.file_path = path
            self.is_modified = False
            self.modificationChanged.emit(False)
            return True
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to open file: {e}")
            return False

    def save_file(self, path=None):
        if path is None:
            path = self.file_path

        if not path:
            return False

        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.text())
            self.file_path = path
            self.is_modified = False
            self.modificationChanged.emit(False)
            return True
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save file: {e}")
            return False
