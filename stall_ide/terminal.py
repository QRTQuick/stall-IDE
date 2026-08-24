import sys
import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QPlainTextEdit
from PyQt5.QtCore import QProcess, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QTextCursor, QColor, QTextCharFormat

class TerminalWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.output = QPlainTextEdit(self)
        self.output.setReadOnly(False)
        font = QFont("Consolas", 10)
        self.output.setFont(font)
        self.output.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #cccccc;
                border: none;
            }
        """)
        self.layout.addWidget(self.output)

        self.process = QProcess(self)
        self.process.readyReadStandardOutput.connect(self.handle_stdout)
        self.process.readyReadStandardError.connect(self.handle_stderr)
        self.process.finished.connect(self.handle_finished)
        
        self.output.keyPressEvent = self.handle_key_press
        
        # Determine shell - enforce Windows preference
        if os.name == 'nt':
            self.shell = "cmd.exe"
        else:
            # Fallback for dev environments
            self.shell = "bash"

        self.start_shell()

    def start_shell(self):
        self.process.start(self.shell)
        
    def handle_stdout(self):
        data = self.process.readAllStandardOutput().data()
        try:
            text = data.decode('utf-8', errors='strict')
        except:
            text = data.decode('cp1252', errors='replace')
        
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.output.setTextCursor(cursor)
        self.output.insertPlainText(text)
        self.output.ensureCursorVisible()

    def handle_stderr(self):
        data = self.process.readAllStandardError().data()
        try:
            text = data.decode('utf-8', errors='strict')
        except:
            text = data.decode('cp1252', errors='replace')

        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.output.setTextCursor(cursor)
        
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("red"))
        cursor.setCharFormat(fmt)
        cursor.insertPlainText(text)
        
        fmt.setForeground(QColor("#cccccc"))
        cursor.setCharFormat(fmt)
        self.output.ensureCursorVisible()

    def handle_finished(self):
        self.output.appendPlainText("\n[Process Terminated]")

    def handle_key_press(self, event):
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # We get the last line
            cursor = self.output.textCursor()
            cursor.movePosition(QTextCursor.End)
            cursor.select(QTextCursor.LineUnderCursor)
            line = cursor.selectedText()
            
            # Since this is a basic terminal, we just take everything after the last > or $
            if '>' in line:
                cmd = line.split('>')[-1].strip()
            elif '$' in line:
                cmd = line.split('$')[-1].strip()
            else:
                cmd = line.strip()

            self.output.appendPlainText("")
            if cmd:
                self.process.write((cmd + '\n').encode('utf-8'))
            else:
                self.process.write(b'\n')
            return

        elif event.key() == Qt.Key_Backspace:
            # Prevent deleting prompt
            cursor = self.output.textCursor()
            if cursor.positionInBlock() > 0:
                super(QPlainTextEdit, self.output).keyPressEvent(event)
            return
            
        super(QPlainTextEdit, self.output).keyPressEvent(event)
        
    def run_command(self, cmd):
        """Run a command specifically."""
        self.process.write((cmd + '\n').encode('utf-8'))

    def terminate(self):
        self.process.kill()
