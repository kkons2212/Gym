"""Shared base dialog providing field wrapping, inline errors, and busy state."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Tuple

from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from styles.color_tokens import STATUS_DANGER, TEXT_SECONDARY


class BaseFormDialog(QDialog):
    """Base QDialog encapsulating common form field, error, and busy helpers."""

    def __init__(
        self,
        parent=None,
        title: Optional[str] = None,
        fixed_width: Optional[int] = None,
        boxed_error: bool = False,
    ) -> None:
        super().__init__(parent)
        if title is not None:
            self.setWindowTitle(title)
        if fixed_width is not None:
            self.setFixedWidth(fixed_width)

        self._is_submitting = False
        self._fields: Dict[str, QWidget] = {}
        self._errors: Dict[str, QLabel] = {}
        self._busy_widgets: List[QWidget] = []
        self._submit_button: Optional[QPushButton] = None
        self._busy_text = "Đang xử lý…"
        self._idle_text: Optional[str] = None
        self._idle_button_texts: Dict[QPushButton, str] = {}

        self.lbl_error = self._create_error_label(boxed=boxed_error)

    def _init_form_layout(
        self,
        margins: Tuple[int, int, int, int] = (24, 20, 24, 20),
        spacing: int = 14,
    ) -> QVBoxLayout:
        """Create and configure the standard vertical form layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(*margins)
        layout.setSpacing(spacing)
        return layout

    def _wrap_field(
        self,
        label_text: str,
        field: QWidget,
        field_key: Optional[str] = None,
    ) -> QWidget:
        """Wrap an input widget with its label and optional inline field error."""
        container = QWidget()
        box = QVBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)

        lbl = QLabel(label_text)
        lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 12px;")
        box.addWidget(lbl)
        box.addWidget(field)

        if field_key and field_key in self._errors:
            box.addWidget(self._errors[field_key])

        return container

    def _create_error_label(self, boxed: bool = False) -> QLabel:
        """Build a hidden inline error label in plain or boxed danger style."""
        label = QLabel()
        label.setWordWrap(True)
        if boxed:
            label.setStyleSheet(
                f"color: {STATUS_DANGER}; background-color: #3D1212; "
                f"border: 1px solid {STATUS_DANGER}; border-radius: 6px; "
                "padding: 8px 10px; font-size: 12px;"
            )
        else:
            label.setStyleSheet(
                f"color: {STATUS_DANGER}; font-size: 12px; font-weight: 500;"
            )
        label.hide()
        return label

    def _register_field_error(
        self, field_key: str, field: QWidget
    ) -> QLabel:
        """Register a field widget and create its hidden inline error label."""
        error = QLabel()
        error.setProperty("error", True)
        error.setStyleSheet(f"color: {STATUS_DANGER}; font-size: 11px;")
        error.hide()
        self._fields[field_key] = field
        self._errors[field_key] = error
        return error

    def _set_field_error(self, field_key: str, message: str) -> None:
        """Highlight an invalid field and display its inline error message."""
        field = self._fields.get(field_key)
        error = self._errors.get(field_key)
        if field is None or error is None:
            self._show_error(message)
            return
        field.setProperty("invalid", True)
        field.style().unpolish(field)
        field.style().polish(field)
        error.setText(message)
        error.show()
        field.setFocus()

    def _show_error(self, message: str) -> None:
        """Display a form-level inline error message."""
        self.lbl_error.setText(message)
        self.lbl_error.show()

    def _clear_error(self) -> None:
        """Clear and hide the form-level inline error label."""
        self.lbl_error.clear()
        self.lbl_error.hide()

    def _clear_errors(self) -> None:
        """Clear all registered field errors and the form-level error label."""
        for field_key, field in self._fields.items():
            field.setProperty("invalid", False)
            field.style().unpolish(field)
            field.style().polish(field)
            self._errors[field_key].clear()
            self._errors[field_key].hide()
        self._clear_error()

    def _configure_busy_controls(
        self,
        widgets: Iterable[QWidget],
        submit_button: Optional[QPushButton] = None,
        busy_text: str = "Đang xử lý…",
        idle_text: Optional[str] = None,
    ) -> None:
        """Register controls and submit button text for busy-state toggles."""
        self._busy_widgets = list(widgets)
        self._submit_button = submit_button
        self._busy_text = busy_text
        if submit_button is not None:
            resolved_idle = (
                idle_text if idle_text is not None else submit_button.text()
            )
            self._idle_text = resolved_idle
            self._idle_button_texts[submit_button] = resolved_idle

    def _set_busy(
        self,
        busy: bool,
        widgets: Optional[Iterable[QWidget]] = None,
        submit_button: Optional[QPushButton] = None,
        busy_text: Optional[str] = None,
        idle_text: Optional[str] = None,
    ) -> None:
        """Toggle busy state, disabling inputs/buttons and updating text."""
        self._is_submitting = busy
        target_widgets = (
            list(widgets) if widgets is not None else list(self._busy_widgets)
        )
        btn = (
            submit_button if submit_button is not None else self._submit_button
        )
        if btn is not None and btn not in target_widgets:
            target_widgets.append(btn)

        for widget in target_widgets:
            widget.setEnabled(not busy)

        if btn is not None:
            if idle_text is not None:
                self._idle_button_texts[btn] = idle_text
            elif btn not in self._idle_button_texts:
                fallback_idle = (
                    self._idle_text
                    if btn is self._submit_button and self._idle_text is not None
                    else btn.text()
                )
                self._idle_button_texts[btn] = fallback_idle

            if busy:
                btn.setText(
                    busy_text if busy_text is not None else self._busy_text
                )
            else:
                btn.setText(self._idle_button_texts[btn])

    def reject(self) -> None:
        if self._is_submitting:
            return
        super().reject()

    def closeEvent(self, event) -> None:
        if self._is_submitting:
            event.ignore()
            return
        super().closeEvent(event)
