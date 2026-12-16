"""
Modular Notification Interface for CaptureMoments.

Currently logs events locally; designed so Amazon SNS email/SMS publishing
can be plugged in later without touching booking or auth route code.
"""

import logging

logger = logging.getLogger("capturemoments.notifications")


class NotificationService:
    def __init__(self, backend: str = "local"):
        self.backend = backend

    def notify_booking_event(self, event_name: str, recipient_email: str, summary: str) -> None:
        logger.info("[%s] Notification (%s) -> %s: %s", self.backend.upper(), event_name, recipient_email, summary)
