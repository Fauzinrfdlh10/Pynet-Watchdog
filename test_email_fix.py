import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add relevant path
sys.path.append(os.getcwd())

from notification import EmailNotifier

class TestEmailNotifier(unittest.TestCase):
    def setUp(self):
        # Configure without default recipient
        self.notifier = EmailNotifier(
            smtp_server="smtp.test.com",
            smtp_port=587,
            sender_email="sender@test.com",
            sender_password="password",
            recipient_email="" # Empty default recipient
        )

    def test_is_configured_without_recipient(self):
        # Should be true even without recipient_email
        self.assertTrue(self.notifier.is_configured)

    @patch('smtplib.SMTP')
    def test_send_notification_multiple_recipients(self, mock_smtp):
        # Setup mock
        mock_server = MagicMock()
        mock_smtp.return_value.__enter__.return_value = mock_server
        
        # Test data
        recipients = "user1@test.com, user2@test.com"
        subject = "Test Subject"
        body = "Test Body"
        
        # Action
        result = self.notifier._send_notification_with_type(subject, body, recipient_email=recipients)
        
        # Verify
        self.assertTrue(result)
        
        # Check sendmail call
        # Arg 1: Sender, Arg 2: Recipients List, Arg 3: Message
        args = mock_server.sendmail.call_args
        self.assertEqual(args[0][0], "sender@test.com")
        self.assertListEqual(args[0][1], ["user1@test.com", "user2@test.com"])
        
        # Check To header in message
        msg_string = args[0][2]
        self.assertIn("To: user1@test.com, user2@test.com", msg_string)

if __name__ == '__main__':
    unittest.main()
