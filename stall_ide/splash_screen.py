"""Animated splash screen shown while Stall IDE starts up.

The splash screen is the one place in the IDE that uses red type: every glyph on
it is rendered in the Quick Red brand red, over a dark painted background with
red lighting.  The rest of the application keeps its existing neutral palette.

Both the entrance and the leaving transition are animated:

* entrance -- the window fades in while easing up from 88% to 100% scale, and the
  individual text lines fade in one after another;
* leaving  -- the window scales up slightly (1.0 -> 1.06) while fading out, then
  the target window is raised and the splash is destroyed.

Any mouse click or key press on the splash skips straight to the leaving
animation.
"""

from PyQt5.QtCore import (QEasingCurve, QParallelAnimationGroup,
                          QPropertyAnimation, QRect, QRectF,
                          QSequentialAnimationGroup, Qt, QTimer, pyqtSignal)
from PyQt5.QtGui import (QColor, QFont, QGuiApplication, QLinearGradient,
                         QPainter, QPainterPath, QPen, QRadialGradient)
from PyQt5.QtWidgets import (QGraphicsOpacityEffect, QLabel, QProgressBar,
                             QVBoxLayout, QWidget)

# Quick Red brand palette -- used by the splash screen only.
BRAND_RED = "#ff2d2d"
BRAND_RED_BRIGHT = "#ff5a4d"
BRAND_RED_DEEP = "#b81c1c"

BRAND_LINE_1 = "BUILT BY"
BRAND_LINE_2 = "Quick Red Tech"
BRAND_LINE_3 = "Software Development Studios"
BRAND_LINE_4 = "STALL IDE \u2022 PYTHON EDITION"

BASE_WIDTH = 620
BASE_HEIGHT = 360

DEFAULT_SPLASH_MS = 2600
ENTER_MS = 620
LEAVE_MS = 420
SKIP_LEAVE_MS = 200

ENTER_SCALE = 0.88
LEAVE_SCALE = 1.06


class _SplashPanel(QWidget):
    """Paints the splash background: dark gradient, red lighting, red frame."""

    def paintEvent(self, event):  # noqa: N802 (Qt naming)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)

        path = QPainterPath()
        path.addRoundedRect(rect, 18.0, 18.0)

        # Base background gradient.
        base = QLinearGradient(rect.topLeft(), rect.bottomRight())
        base.setColorAt(0.0, QColor("#1c2027"))
        base.setColorAt(0.55, QColor("#12151a"))
        base.setColorAt(1.0, QColor("#0b0d10"))
        painter.fillPath(path, base)

        # Red glow bleeding in from the top-left corner.
        glow = QRadialGradient(rect.left() + rect.width() * 0.16,
                               rect.top() + rect.height() * 0.10,
                               rect.width() * 0.95)
        glow.setColorAt(0.0, QColor(255, 45, 45, 78))
        glow.setColorAt(0.55, QColor(255, 45, 45, 22))
        glow.setColorAt(1.0, QColor(255, 45, 45, 0))
        painter.fillPath(path, glow)

        # A second, warmer glow from the bottom-right for depth.
        glow2 = QRadialGradient(rect.right() - rect.width() * 0.12,
                                rect.bottom() - rect.height() * 0.05,
                                rect.width() * 0.8)
        glow2.setColorAt(0.0, QColor(255, 90, 77, 40))
        glow2.setColorAt(1.0, QColor(255, 90, 77, 0))
        painter.fillPath(path, glow2)

        # Faint diagonal hatching so the background is not a flat block.
        painter.save()
        painter.setClipPath(path)
        pen = QPen(QColor(255, 255, 255, 7))
        pen.setWidthF(1.0)
        painter.setPen(pen)
        step = 26
        span = int(rect.width() + rect.height())
        top = int(rect.top())
        bottom = int(rect.bottom())
        left = int(rect.left())
        for offset in range(-int(rect.height()), span, step):
            painter.drawLine(left + offset, bottom, left + offset + bottom - top, top)
        painter.restore()

        # Brand rule across the top edge of the card.
        rule = QPainterPath()
        rule.addRoundedRect(QRectF(rect.left(), rect.top(), rect.width(), 4.0), 2.0, 2.0)
        rule_grad = QLinearGradient(rect.left(), 0.0, rect.right(), 0.0)
        rule_grad.setColorAt(0.0, QColor(BRAND_RED_DEEP))
        rule_grad.setColorAt(0.5, QColor(BRAND_RED_BRIGHT))
        rule_grad.setColorAt(1.0, QColor(BRAND_RED_DEEP))
        painter.fillPath(rule, rule_grad)

        # Outer frame.
        frame_pen = QPen(QColor(255, 45, 45, 120))
        frame_pen.setWidthF(1.4)
        painter.setPen(frame_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)


class SplashScreen(QWidget):
    """Frameless, translucent splash window with animated entrance and exit."""

    #: Emitted once the entrance animation has completed.
    entered = pyqtSignal()
    #: Emitted once the leaving animation has completed and the splash is gone.
    finished = pyqtSignal()

    def __init__(self, duration_ms=DEFAULT_SPLASH_MS, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint |
                            Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setWindowOpacity(0.0)
        self.setFocusPolicy(Qt.StrongFocus)

        self._duration_ms = max(int(duration_ms), 600)
        self._leave_ms = LEAVE_MS
        self._target_window = None
        self._finishing = False
        self._entered_emitted = False

        self._panel = _SplashPanel(self)
        self._panel.setObjectName("splashPanel")
        self._build_content()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._panel)

        self._fade_effect = QGraphicsOpacityEffect(self._panel)
        self._fade_effect.setOpacity(1.0)
        self._panel.setGraphicsEffect(self._fade_effect)

        self.setGeometry(self._rect_at_scale(ENTER_SCALE))

        self._enter_group = None
        self._leave_group = None
        self._progress_anim = None
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(True)
        self._auto_timer.timeout.connect(self.finish)

    # ------------------------------------------------------------------
    # Content
    # ------------------------------------------------------------------
    def _build_content(self):
        layout = QVBoxLayout(self._panel)
        layout.setContentsMargins(56, 46, 56, 40)
        layout.setSpacing(0)

        self.kicker = self._make_label(BRAND_LINE_1, 10, weight=QFont.Bold,
                                       spacing=5.0, alpha=175)
        self.brand = self._make_label(BRAND_LINE_2, 38, weight=QFont.Black,
                                      alpha=255)
        self.studio = self._make_label(BRAND_LINE_3, 14,
                                       weight=QFont.DemiBold, spacing=1.2,
                                       alpha=225)
        self.product = self._make_label(BRAND_LINE_4, 9, weight=QFont.Bold,
                                        spacing=3.6, alpha=140)

        layout.addWidget(self.kicker)
        layout.addSpacing(6)
        layout.addWidget(self.brand)
        layout.addSpacing(2)
        layout.addWidget(self.studio)
        layout.addStretch(1)
        layout.addWidget(self.product)
        layout.addSpacing(14)

        self.progress = QProgressBar(self._panel)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setStyleSheet(
            "QProgressBar { border: none; border-radius: 2px;"
            " background-color: rgba(255, 45, 45, 36); }"
            "QProgressBar::chunk { border-radius: 2px;"
            " background-color: %s; }" % BRAND_RED
        )
        layout.addWidget(self.progress)

        self._text_labels = [self.kicker, self.brand, self.studio, self.product]
        self._label_effects = []
        for label in self._text_labels:
            effect = QGraphicsOpacityEffect(label)
            effect.setOpacity(0.0)
            label.setGraphicsEffect(effect)
            self._label_effects.append(effect)

    @staticmethod
    def _make_label(text, point_size, weight=QFont.Normal, spacing=0.0, alpha=255):
        label = QLabel(text)
        font = QFont("Segoe UI", point_size)
        font.setWeight(weight)
        if spacing:
            font.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
        label.setFont(font)
        color = QColor(BRAND_RED)
        color.setAlpha(alpha)
        label.setStyleSheet("QLabel { color: %s; background: transparent;"
                            " border: none; }" % color.name(QColor.HexArgb))
        label.setAttribute(Qt.WA_TranslucentBackground, True)
        return label

    # ------------------------------------------------------------------
    # Geometry helpers
    # ------------------------------------------------------------------
    def _screen_geometry(self):
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            return screen.availableGeometry()
        return QRect(0, 0, 1024, 768)

    def _rect_at_scale(self, scale):
        screen = self._screen_geometry()
        width = int(BASE_WIDTH * scale)
        height = int(BASE_HEIGHT * scale)
        x = screen.x() + (screen.width() - width) // 2
        y = screen.y() + (screen.height() - height) // 2
        return QRect(x, y, width, height)

    # ------------------------------------------------------------------
    # Animations
    # ------------------------------------------------------------------
    def start_enter_animation(self):
        """Fade + scale the window in, then fade the text lines in one by one."""
        group = QParallelAnimationGroup(self)

        opacity = QPropertyAnimation(self, b"windowOpacity", group)
        opacity.setDuration(ENTER_MS)
        opacity.setStartValue(0.0)
        opacity.setEndValue(1.0)
        opacity.setEasingCurve(QEasingCurve.OutCubic)
        group.addAnimation(opacity)

        self._enter_start = self._rect_at_scale(ENTER_SCALE)
        self._enter_target = self._rect_at_scale(1.0)
        grow = QPropertyAnimation(self, b"geometry", group)
        grow.setDuration(ENTER_MS)
        grow.setStartValue(self._enter_start)
        grow.setEndValue(self._enter_target)
        grow.setEasingCurve(QEasingCurve.OutCubic)
        group.addAnimation(grow)

        # Staggered line reveal.
        delay = 140
        for effect in self._label_effects:
            line = QSequentialAnimationGroup(group)
            line.addPause(delay)
            reveal = QPropertyAnimation(effect, b"opacity", group)
            reveal.setDuration(360)
            reveal.setStartValue(0.0)
            reveal.setEndValue(1.0)
            reveal.setEasingCurve(QEasingCurve.OutQuad)
            line.addAnimation(reveal)
            group.addAnimation(line)
            delay += 110

        group.finished.connect(self._on_entered)
        self._enter_group = group
        group.start()

        # The progress line runs on its own timeline across the whole splash
        # lifetime, so it cannot hold back the ``entered`` signal above.
        self._progress_anim = QPropertyAnimation(self.progress, b"value", self)
        self._progress_anim.setDuration(self._duration_ms)
        self._progress_anim.setStartValue(0)
        self._progress_anim.setEndValue(100)
        self._progress_anim.setEasingCurve(QEasingCurve.InOutSine)
        self._progress_anim.start()

        self._auto_timer.start(self._duration_ms)

    def _on_entered(self):
        self.setGeometry(self._rect_at_scale(1.0))
        for effect in self._label_effects:
            effect.setOpacity(1.0)
        if not self._entered_emitted:
            self._entered_emitted = True
            self.entered.emit()

    def finish(self, target_window=None):
        """Play the leaving animation, then hand over to ``target_window``."""
        if self._finishing:
            return
        self._finishing = True
        self._auto_timer.stop()

        if target_window is not None:
            self._target_window = target_window

        # If the entrance animation is still running, snap to its end state so
        # the leaving animation always starts from a consistent place.
        if (self._enter_group is not None and
                self._enter_group.state() != QParallelAnimationGroup.Stopped):
            self._enter_group.stop()
        if (self._progress_anim is not None and
                self._progress_anim.state() != QPropertyAnimation.Stopped):
            self._progress_anim.stop()
            self.progress.setValue(100)
        self._on_entered()

        group = QParallelAnimationGroup(self)

        fade = QPropertyAnimation(self, b"windowOpacity", group)
        fade.setDuration(self._leave_ms)
        fade.setStartValue(float(self.windowOpacity()))
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.InCubic)
        group.addAnimation(fade)

        shrink = QPropertyAnimation(self, b"geometry", group)
        shrink.setDuration(self._leave_ms)
        shrink.setStartValue(self.geometry())
        shrink.setEndValue(self._rect_at_scale(LEAVE_SCALE))
        shrink.setEasingCurve(QEasingCurve.InCubic)
        group.addAnimation(shrink)

        # Record the animation targets so callers/tests can assert the
        # entrance/leaving geometry without racing the wall clock.
        self._leave_target = self._rect_at_scale(LEAVE_SCALE)
        self._leave_start = QRect(self.geometry())

        group.finished.connect(self._on_left)
        self._leave_group = group
        group.start()

    def skip(self):
        """Leave immediately (mouse click / key press on the splash)."""
        if self._finishing:
            return
        self._leave_ms = SKIP_LEAVE_MS
        self.finish()

    def _on_left(self):
        window = self._target_window
        self.hide()
        if window is not None:
            window.raise_()
            window.activateWindow()
        self.finished.emit()
        self.deleteLater()

    # ------------------------------------------------------------------
    # Interaction
    # ------------------------------------------------------------------
    def mousePressEvent(self, event):  # noqa: N802 (Qt naming)
        self.skip()
        super().mousePressEvent(event)

    def keyPressEvent(self, event):  # noqa: N802 (Qt naming)
        self.skip()
        super().keyPressEvent(event)

    def showEvent(self, event):  # noqa: N802 (Qt naming)
        super().showEvent(event)
        if self._enter_group is None:
            QTimer.singleShot(0, self.start_enter_animation)
