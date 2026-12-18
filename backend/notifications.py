import logging
import os
from typing import Optional

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)

DEFAULT_AWS_REGION = "ap-southeast-2"
DEFAULT_TOPIC_ARN = "arn:aws:sns:ap-southeast-2:931858724796:booking_notifications"


class NotificationService:
    """AWS SNS-only notification service for booking alerts."""

    def __init__(self, region_name: Optional[str] = None, topic_arn: Optional[str] = None):
        self.region_name = region_name or os.getenv("AWS_REGION", DEFAULT_AWS_REGION)
        self.topic_arn = topic_arn or os.getenv("SNS_TOPIC_ARN", DEFAULT_TOPIC_ARN)
        self.sns = boto3.client("sns", region_name=self.region_name)

    def notify_booking_event(
        self,
        event_name: str,
        recipient_email: str,
        summary: str,
        recipient_phone: str = "",
    ) -> Optional[str]:
        message = f"Booking Update: {event_name}\n\n{summary}"
        if recipient_email:
            message += f"\nRecipient Email: {recipient_email}"
        if recipient_phone:
            message += f"\nRecipient Phone: {recipient_phone}"

        subject = f"Booking Update: {event_name}"[:100]  # SNS email subjects max 100 chars

        try:
            response = self.sns.publish(
                TopicArn=self.topic_arn,
                Subject=subject,
                Message=message,
            )
            message_id = response.get("MessageId")
            logger.info("SNS topic alert published to %s | MessageId=%s", self.topic_arn, message_id)
            return message_id
        except ClientError as exc:
            error_info = exc.response.get("Error", {})
            logger.error(
                "SNS ClientError for %s (%s): %s",
                self.topic_arn,
                error_info.get("Code", "Unknown"),
                error_info.get("Message", str(exc)),
            )
            return None
        except BotoCoreError as exc:
            logger.error("SNS BotoCoreError for %s: %s", self.topic_arn, exc)
            return None