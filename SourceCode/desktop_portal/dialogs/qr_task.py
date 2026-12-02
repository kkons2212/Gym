"""Shared background QRunnable task for generating VietQR payment payloads."""

from __future__ import annotations

from PyQt6.QtCore import QObject, QRunnable, pyqtSignal

from services.vietqr_service import VietQrService


class QrSignals(QObject):
    """Signals emitted when VietQR generation finishes."""

    finished = pyqtSignal(bool, str)


class QrGenerationTask(QRunnable):
    """Background task generating VietQR payload off the UI thread."""

    def __init__(
        self, service: VietQrService, amount: int, invoice_code: str
    ) -> None:
        super().__init__()
        self.service = service
        self.amount = amount
        self.invoice_code = invoice_code
        self.signals = QrSignals()

    def run(self) -> None:
        success, result = self.service.generate_qr_payment(
            self.amount, self.invoice_code
        )
        self.signals.finished.emit(success, result)


# Backward-compatible private aliases matching existing dialogs.
_QrSignals = QrSignals
_QrGenerationTask = QrGenerationTask
