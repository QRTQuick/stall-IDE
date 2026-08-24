"""Terms & Conditions for Stall IDE.

This module owns three things:

1. ``TERMS_HTML``        -- the legal text itself, rendered as rich text.
2. ``TermsDialog``       -- the dialog used both for the first-run acceptance
                            gate and for reading the terms later from the
                            Help menu.
3. Persistence helpers   -- the acceptance decision is stored in a small JSON
                            file under the user's config directory so the gate
                            is only ever shown once per terms version.
"""

import json
import os

from PyQt5.QtCore import QStandardPaths, Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel,
                             QPushButton, QTextBrowser, QVBoxLayout)

TERMS_VERSION = "1.0"
TERMS_TITLE = "Stall IDE \u2014 Terms & Conditions"
STUDIO = "Quick Red Tech Software Development Studios"

CONFIG_FILENAME = "config.json"


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------
def config_dir():
    """Directory used for Stall IDE's per-user settings."""
    location = QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation)
    if not location:
        location = os.path.join(os.path.expanduser("~"), ".stall_ide")
    return location


def config_path():
    return os.path.join(config_dir(), CONFIG_FILENAME)


def load_config():
    """Return the stored settings dict, or an empty dict if unreadable."""
    path = config_path()
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(data):
    """Persist ``data``; returns True on success."""
    try:
        os.makedirs(config_dir(), exist_ok=True)
        with open(config_path(), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
        return True
    except OSError:
        return False


def terms_accepted():
    """True when the user has accepted the *current* terms version."""
    return load_config().get("terms_accepted_version") == TERMS_VERSION


def record_terms_acceptance():
    """Store that the current terms version has been accepted."""
    data = load_config()
    data["terms_accepted_version"] = TERMS_VERSION
    return save_config(data)


def clear_terms_acceptance():
    """Forget the acceptance so the gate is shown again on next launch."""
    data = load_config()
    data.pop("terms_accepted_version", None)
    return save_config(data)


# ---------------------------------------------------------------------------
# The document
# ---------------------------------------------------------------------------
TERMS_HTML = """
<h2 style="color:#cccccc;">Terms &amp; Conditions</h2>
<p style="color:#9aa0a6;">Stall IDE &mdash; Python Edition &middot; Terms version {version}</p>
<p style="color:#cccccc;">Brought to you by <b>{studio}</b>.</p>

<h3 style="color:#cccccc;">1. Acceptance of these Terms</h3>
<p style="color:#cccccc;">By installing, launching or otherwise using Stall IDE (the &ldquo;Software&rdquo;), you
agree to be bound by these Terms &amp; Conditions. If you do not agree with any part of
them, decline at the prompt and do not install or use the Software.</p>

<h3 style="color:#cccccc;">2. The Software</h3>
<p style="color:#cccccc;">The Software is a desktop integrated development environment for writing and running
Python code. It bundles a code editor, an integrated terminal and a graphical package
manager. It is provided as a standalone desktop application and does not require an
account.</p>

<h3 style="color:#cccccc;">3. Licence</h3>
<p style="color:#cccccc;">The Software is released under the MIT Licence. Subject to these Terms, you are granted
a personal, non-exclusive, non-transferable licence to use, copy, modify, merge, publish,
distribute, sublicense and sell copies of the Software, provided the copyright notice and
the licence text are included in all copies or substantial portions of the Software.</p>

<h3 style="color:#cccccc;">4. Your Code and Your Data</h3>
<p style="color:#cccccc;">You keep every right, title and interest in the files you create, open, edit or run with
the Software. Nothing in these Terms transfers ownership of your work to us. You are solely
responsible for backing up your files; the Software writes directly to the locations you
choose and does not keep copies of its own.</p>

<h3 style="color:#cccccc;">5. Running Code and Using the Terminal</h3>
<p style="color:#cccccc;">The Software can execute arbitrary programs on your computer, including the Python
scripts you open and any command you type into the integrated terminal or install through
the package manager. <b>You are entirely responsible for everything executed through the
Software.</b> Opening a file from an untrusted source may run malicious code with your own
user privileges. Review code before you run it.</p>

<h3 style="color:#cccccc;">6. Third-Party Components</h3>
<p style="color:#cccccc;">The Software is built on separate open-source projects &mdash; including Qt / PyQt5,
QScintilla, qtawesome and pywin32 &mdash; each of which remains subject to its own licence.
Nothing in these Terms limits or overrides those licences.</p>

<h3 style="color:#cccccc;">7. Privacy</h3>
<p style="color:#cccccc;">The Software does not collect, transmit or sell personal data. It stores a small local
settings file on your machine (for example, recording that you accepted these Terms) and
nothing else. Because the Software has no network features of its own, any data leaving your
computer does so as a result of code or commands that you chose to run.</p>

<h3 style="color:#cccccc;">8. No Warranty</h3>
<p style="color:#cccccc;">The Software is provided &ldquo;as is&rdquo; and &ldquo;as available&rdquo;, without warranty of any
kind, express or implied, including but not limited to the warranties of merchantability,
fitness for a particular purpose and non-infringement. We do not warrant that the Software
will be uninterrupted, error-free or free of harmful components.</p>

<h3 style="color:#cccccc;">9. Limitation of Liability</h3>
<p style="color:#cccccc;">To the maximum extent permitted by law, in no event shall the authors or copyright
holders be liable for any claim, damages or other liability &mdash; including loss of data,
lost profits or business interruption &mdash; whether in an action of contract, tort or
otherwise, arising from, out of or in connection with the Software or the use or other
dealings in the Software.</p>

<h3 style="color:#cccccc;">10. Indemnity</h3>
<p style="color:#cccccc;">You agree to indemnify and hold harmless the authors and copyright holders from any
claim arising out of your use of the Software, the code you run with it, or your breach of
these Terms.</p>

<h3 style="color:#cccccc;">11. Changes to these Terms</h3>
<p style="color:#cccccc;">These Terms may be updated from time to time. When the terms version changes, the
Software will ask you to accept the updated Terms before it opens. Continued use of the
Software after accepting an update constitutes acceptance of the revised Terms.</p>

<h3 style="color:#cccccc;">12. Termination</h3>
<p style="color:#cccccc;">This licence ends automatically if you breach these Terms. On termination you must stop
using the Software and remove all copies from your systems. Sections 4, 8, 9 and 10 survive
termination.</p>

<h3 style="color:#cccccc;">13. Governing Law</h3>
<p style="color:#cccccc;">These Terms are governed by the laws of the jurisdiction in which you use the Software.
Any dispute arising from them shall be resolved in the competent courts of that
jurisdiction.</p>

<h3 style="color:#cccccc;">14. Contact</h3>
<p style="color:#cccccc;">Questions about these Terms can be directed to {studio}.</p>
""".format(version=TERMS_VERSION, studio=STUDIO)


# ---------------------------------------------------------------------------
# Dialog
# ---------------------------------------------------------------------------
class TermsDialog(QDialog):
    """Shows the terms, optionally requiring explicit acceptance.

    ``require_acceptance=True`` renders the first-run gate: the Accept button
    stays disabled until the reader ticks the agreement box, and a Decline
    button is offered.  Otherwise the dialog is a plain read-only viewer opened
    from the Help menu.
    """

    def __init__(self, parent=None, require_acceptance=False):
        super().__init__(parent)
        self.require_acceptance = require_acceptance

        self.setWindowTitle(TERMS_TITLE if not require_acceptance
                            else "Welcome to Stall IDE \u2014 " + TERMS_TITLE)
        self.resize(720, 620)
        self.setMinimumSize(520, 420)
        if require_acceptance:
            self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        if require_acceptance:
            header = QLabel("Please read and accept the Terms & Conditions to continue.")
        else:
            header = QLabel("Terms & Conditions")
        header_font = QFont(header.font())
        header_font.setPointSize(header_font.pointSize() + 2)
        header_font.setBold(True)
        header.setFont(header_font)
        layout.addWidget(header)

        self.viewer = QTextBrowser(self)
        self.viewer.setOpenExternalLinks(True)
        self.viewer.setHtml(TERMS_HTML)
        self.viewer.setStyleSheet(
            "QTextBrowser { background-color: #1e1e1e; color: #cccccc;"
            " border: 1px solid #3e4451; border-radius: 4px; padding: 12px; }"
        )
        layout.addWidget(self.viewer, 1)

        self.agree_check = None
        if require_acceptance:
            self.agree_check = QCheckBox(
                "I have read and agree to the Terms && Conditions", self)
            self.agree_check.toggled.connect(self._sync_accept_button)
            layout.addWidget(self.agree_check)

        buttons = QHBoxLayout()
        buttons.addStretch(1)

        if require_acceptance:
            self.decline_btn = QPushButton("Decline", self)
            self.decline_btn.clicked.connect(self.reject)
            buttons.addWidget(self.decline_btn)

            self.accept_btn = QPushButton("Accept", self)
            self.accept_btn.setDefault(True)
            self.accept_btn.setEnabled(False)
            self.accept_btn.clicked.connect(self._on_accept)
            buttons.addWidget(self.accept_btn)
            self._sync_accept_button(False)
        else:
            self.close_btn = QPushButton("Close", self)
            self.close_btn.setDefault(True)
            self.close_btn.clicked.connect(self.accept)
            buttons.addWidget(self.close_btn)

        layout.addLayout(buttons)

        self.setStyleSheet(
            "QDialog { background-color: #2c313a; color: #cccccc; }"
            "QLabel { color: #cccccc; }"
            "QCheckBox { color: #cccccc; }"
        )

    def _sync_accept_button(self, _checked=False):
        if self.agree_check is not None:
            self.accept_btn.setEnabled(self.agree_check.isChecked())

    def _on_accept(self):
        record_terms_acceptance()
        self.accept()

    def closeEvent(self, event):  # noqa: N802 (Qt naming)
        # Closing the first-run gate without ticking the box counts as declining.
        if self.require_acceptance and self.result() != QDialog.Accepted:
            self.reject()
        super().closeEvent(event)
