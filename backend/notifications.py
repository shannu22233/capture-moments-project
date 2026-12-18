import logging
import os
from typing import Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)

DEFAULT_AWS_REGION = "ap-southeast-2"


class NotificationService:
    """AWS SNS-only notification service for booking alerts."""

    def __init__(self, region_name: Optional[str] = None):
        self.region_name = region_name or os.getenv("AWS_REGION", DEFAULT_AWS_REGION)
        self.sns = boto3.client("sns", region_name=self.region_name)

    def notify_booking_event(
        self,
        event_name: str,
        recipient_email: str,
        summary: str,
        recipient_phone: str,
    ) -> Optional[str]:
        if not recipient_phone:
            logger.warning("SNS alert skipped for event=%s: no recipient_phone provided.", event_name)
            return None

        phone = str(recipient_phone).strip()
        if not phone.startswith("+"):
            phone = f"+91{phone}"

        message = f"Booking Update: {event_name} - {summary}"
        try:
            response = self.sns.publish(
                PhoneNumber=phone,
                Message=message,
            )
            message_id = response.get("MessageId")
            logger.info("SNS alert delivered to %s | MessageId=%s", phone, message_id)
            return message_id
        except ClientError as exc:
            error_info = exc.response.get("Error", {})
            logger.error(
                "SNS ClientError for %s (%s): %s",
                phone,
                error_info.get("Code", "Unknown"),
                error_info.get("Message", str(exc)),
            )
            return None
        except BotoCoreError as exc:
            logger.error("SNS BotoCoreError for %s: %s", phone, exc)
            return None