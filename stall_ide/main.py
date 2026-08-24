import sys
import os
import subprocess
from PyQt5.QtWidgets import (QApplication, QMainWindow, QAction, QFileDialog, 
                             QMessageBox, QSplitter, QVBoxLayout, QWidget, QToolBar,
                             QTabWidget, QDialog)
from PyQt5.QtCore import Qt, QSize
import qtawesome as qta

# Try importing pywin32 to fulfill requirement
try:
    import win32api
    import win32con
    import win32gui
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

from stall_ide.editor import PythonEditor
from stall_ide.terminal import TerminalWidget
from stall_ide.pip_manager import PipManager
from stall_ide.splash_screen import SplashScreen
from stall_ide.terms import STUDIO, TermsDialog, terms_accepted

class StallIDE(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Optionally use win32api to get username for the title if on Windows
        title_suffix = ""
        if HAS_WIN32:
            try:
                username = win32api.GetUserName()
                title_suffix = f" - {username}'s Workspace"
            except:
                pass

        self.setWindowTitle(f"Stall IDE - Python Edition{title_suffix}")
        self.resize(1024, 768)

        # Apply dark styling with windows-friendly tweaks if needed
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2c313a;
                color: #cccccc;
            }
            QToolBar {
                background-color: #21252b;
                border: none;
            }
            QMenuBar {
                background-color: #21252b;
                color: #cccccc;
            }
            QMenuBar::item:selected {
                background-color: #3e4451;
            }
            QMenu {
                background-color: #21252b;
                color: #cccccc;
            }
            QMenu::item:selected {
                background-color: #3e4451;
            }
        """)

        if HAS_WIN32:
            # We can use win32gui to maximize the window natively or do something specific
            # but PyQt showMaximized is safer cross-platform. We just demonstrate pywin32 use.
            pass

        # Main splitter
        self.splitter = QSplitter(Qt.Vertical)
        self.setCentralWidget(self.splitter)

        # Tabs for editors
        self.editor_tabs = QTabWidget()
        self.editor_tabs.setTabsClosable(True)
        self.editor_tabs.tabCloseRequested.connect(self.close_tab)
        self.editor_tabs.setStyleSheet("""
            QTabWidget::pane { border: 0; }
            QTabBar::tab { background: #21252b; color: #888; padding: 8px; border-right: 1px solid #1e1e1e;}
            QTabBar::tab:selected { background: #2c313a; color: #ccc; }
        """)
        self.splitter.addWidget(self.editor_tabs)

        # Bottom panel for terminal
        self.terminal = TerminalWidget()
        self.splitter.addWidget(self.terminal)

        self.splitter.setSizes([500, 200])

        self.setup_actions()
        self.setup_menus()
        self.setup_toolbar()

        # New file on startup
        self.new_file()

        # Keep a reference to pip manager
        self.pip_manager_window = None

    def setup_actions(self):
        self.act_new = QAction(qta.icon('fa5s.file', color='#ccc'), "New", self)
        self.act_new.setShortcut("Ctrl+N")
        self.act_new.triggered.connect(self.new_file)

        self.act_open = QAction(qta.icon('fa5s.folder-open', color='#ccc'), "Open", self)
        self.act_open.setShortcut("Ctrl+O")
        self.act_open.triggered.connect(self.open_file)

        self.act_save = QAction(qta.icon('fa5s.save', color='#ccc'), "Save", self)
        self.act_save.setShortcut("Ctrl+S")
        self.act_save.triggered.connect(self.save_file)

        self.act_run = QAction(qta.icon('fa5s.play', color='#98c379'), "Run", self)
        self.act_run.setShortcut("F5")
        self.act_run.triggered.connect(self.run_code)

        self.act_pip = QAction(qta.icon('fa5s.box', color='#e5c07b'), "Pip Manager", self)
        self.act_pip.triggered.connect(self.show_pip_manager)

        self.act_terms = QAction(qta.icon('fa5s.balance-scale', color='#ccc'),
                                 "Terms && Conditions", self)
        self.act_terms.triggered.connect(self.show_terms)

        self.act_about = QAction(qta.icon('fa5s.info-circle', color='#61afef'),
                                 "About Stall IDE", self)
        self.act_about.triggered.connect(self.show_about)

    def setup_menus(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("File")
        file_menu.addAction(self.act_new)
        file_menu.addAction(self.act_open)
        file_menu.addAction(self.act_save)
        file_menu.addSeparator()
        
        exit_act = QAction(qta.icon('fa5s.times', color='#e06c75'), "Exit", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        tools_menu = menubar.addMenu("Tools")
        tools_menu.addAction(self.act_run)
        tools_menu.addAction(self.act_pip)

        help_menu = menubar.addMenu("Help")
        help_menu.addAction(self.act_terms)
        help_menu.addSeparator()
        help_menu.addAction(self.act_about)

    def setup_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setIconSize(QSize(20, 20))
        self.addToolBar(toolbar)

        toolbar.addAction(self.act_new)
        toolbar.addAction(self.act_open)
        toolbar.addAction(self.act_save)
        toolbar.addSeparator()
        toolbar.addAction(self.act_run)
        toolbar.addAction(self.act_pip)
        toolbar.addSeparator()
        toolbar.addAction(self.act_terms)

    def get_current_editor(self):
        return self.editor_tabs.currentWidget()

    def new_file(self):
        editor = PythonEditor()
        editor.modificationChanged.connect(self.update_tab_title)
        idx = self.editor_tabs.addTab(editor, "Untitled")
        self.editor_tabs.setCurrentIndex(idx)

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Python File", "", "Python Files (*.py);;All Files (*)")
        if path:
            editor = PythonEditor()
            if editor.load_file(path):
                editor.modificationChanged.connect(self.update_tab_title)
                filename = os.path.basename(path)
                idx = self.editor_tabs.addTab(editor, filename)
                self.editor_tabs.setCurrentIndex(idx)

    def save_file(self):
        editor = self.get_current_editor()
        if not editor:
            return

        if editor.file_path:
            editor.save_file()
            self.update_tab_title(False)
        else:
            path, _ = QFileDialog.getSaveFileName(self, "Save Python File", "", "Python Files (*.py);;All Files (*)")
            if path:
                editor.save_file(path)
                self.editor_tabs.setTabText(self.editor_tabs.currentIndex(), os.path.basename(path))

    def update_tab_title(self, modified):
        idx = self.editor_tabs.currentIndex()
        if idx < 0:
            return
        
        editor = self.editor_tabs.widget(idx)
        title = os.path.basename(editor.file_path) if editor.file_path else "Untitled"
        
        if modified:
            title += " *"
            
        self.editor_tabs.setTabText(idx, title)

    def close_tab(self, index):
        editor = self.editor_tabs.widget(index)
        if editor.is_modified:
            reply = QMessageBox.question(self, 'Save?', 'Save changes before closing?', 
                                         QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if reply == QMessageBox.Yes:
                self.editor_tabs.setCurrentIndex(index)
                self.save_file()
            elif reply == QMessageBox.Cancel:
                return
                
        self.editor_tabs.removeTab(index)
        editor.deleteLater()

    def run_code(self):
        editor = self.get_current_editor()
        if not editor:
            return

        if not editor.file_path or editor.is_modified:
            self.save_file()
            
        if not editor.file_path:
            return # Save cancelled

        # Run in terminal
        cmd = f'"{sys.executable}" "{editor.file_path}"'
        self.terminal.run_command(cmd)

    def show_pip_manager(self):
        if not self.pip_manager_window:
            self.pip_manager_window = PipManager()
        self.pip_manager_window.show()
        self.pip_manager_window.list_packages()

    def show_terms(self):
        dialog = TermsDialog(self, require_acceptance=False)
        dialog.exec_()

    def show_about(self):
        QMessageBox.about(
            self,
            "About Stall IDE",
            "<h3>Stall IDE &mdash; Python Edition</h3>"
            "<p>A Python-focused desktop IDE with an integrated editor, "
            "terminal and package manager.</p>"
            "<p>Built by <b>{}</b>.</p>".format(STUDIO),
        )

def run():
    app = QApplication(sys.argv)
    app.setApplicationName("Stall IDE")
    app.setOrganizationName("Quick Red Tech")

    # Keep strong references alive for the whole session: the splash hands off
    # to the main window before it destroys itself.
    session = {"window": None}

    splash = SplashScreen()

    def on_splash_entered():
        # First launch (or updated terms): gate the IDE behind acceptance.
        if not terms_accepted():
            dialog = TermsDialog(require_acceptance=True)
            if dialog.exec_() != QDialog.Accepted:
                # Declined -> play the leaving animation and quit.
                splash.finish()
                return

        window = StallIDE()
        session["window"] = window
        window.show()
        splash.finish(window)

    def on_splash_finished():
        if session["window"] is None:
            app.quit()

    splash.entered.connect(on_splash_entered)
    splash.finished.connect(on_splash_finished)
    splash.show()

    sys.exit(app.exec_())

if __name__ == "__main__":
    run()
