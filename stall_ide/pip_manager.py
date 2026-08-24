import subprocess
import sys
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLineEdit, QListWidget, QLabel, QMessageBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt

class PipWorker(QThread):
    output_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool, str)

    def __init__(self, command, args):
        super().__init__()
        self.command = command
        self.args = args

    def run(self):
        try:
            cmd = [sys.executable, "-m", "pip", self.command] + self.args
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            
            output_log = []
            while True:
                line = process.stdout.readline()
                if not line and process.poll() is not None:
                    break
                if line:
                    self.output_signal.emit(line.strip())
                    output_log.append(line.strip())
                    
            return_code = process.poll()
            if return_code == 0:
                self.finished_signal.emit(True, "Success")
            else:
                self.finished_signal.emit(False, "\n".join(output_log[-5:]))
        except Exception as e:
            self.finished_signal.emit(False, str(e))


class PipManager(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Pip Package Manager")
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)
        
        # Search / Install bar
        h_layout = QHBoxLayout()
        self.package_input = QLineEdit()
        self.package_input.setPlaceholderText("Enter package name...")
        h_layout.addWidget(self.package_input)
        
        self.install_btn = QPushButton("Install")
        self.install_btn.clicked.connect(self.install_package)
        h_layout.addWidget(self.install_btn)
        
        self.uninstall_btn = QPushButton("Uninstall")
        self.uninstall_btn.clicked.connect(self.uninstall_package)
        h_layout.addWidget(self.uninstall_btn)
        
        layout.addLayout(h_layout)
        
        # List installed packages
        self.list_btn = QPushButton("Refresh Installed Packages")
        self.list_btn.clicked.connect(self.list_packages)
        layout.addWidget(self.list_btn)
        
        self.package_list = QListWidget()
        layout.addWidget(self.package_list)
        
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        self.worker = None

    def list_packages(self):
        self.status_label.setText("Fetching packages...")
        self.package_list.clear()
        
        self.worker = PipWorker("list", [])
        self.worker.output_signal.connect(self.add_to_list)
        self.worker.finished_signal.connect(self.on_list_finished)
        self.worker.start()

    def add_to_list(self, line):
        if not line.startswith("Package") and not line.startswith("-----"):
            self.package_list.addItem(line)

    def on_list_finished(self, success, msg):
        if success:
            self.status_label.setText("Packages listed successfully.")
        else:
            self.status_label.setText(f"Error: {msg}")

    def install_package(self):
        pkg = self.package_input.text().strip()
        if not pkg:
            return
            
        self.status_label.setText(f"Installing {pkg}...")
        self.install_btn.setEnabled(False)
        self.uninstall_btn.setEnabled(False)
        
        self.worker = PipWorker("install", [pkg])
        self.worker.finished_signal.connect(self.on_action_finished)
        self.worker.start()

    def uninstall_package(self):
        pkg = self.package_input.text().strip()
        if not pkg:
            return
            
        self.status_label.setText(f"Uninstalling {pkg}...")
        self.install_btn.setEnabled(False)
        self.uninstall_btn.setEnabled(False)
        
        self.worker = PipWorker("uninstall", ["-y", pkg])
        self.worker.finished_signal.connect(self.on_action_finished)
        self.worker.start()

    def on_action_finished(self, success, msg):
        self.install_btn.setEnabled(True)
        self.uninstall_btn.setEnabled(True)
        if success:
            self.status_label.setText("Action completed successfully.")
            self.list_packages()
        else:
            self.status_label.setText("Action failed.")
            QMessageBox.warning(self, "Error", f"Operation failed:\n{msg}")
