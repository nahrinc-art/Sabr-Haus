"""
Email Service - Modular design for easy provider switching
Supports: Gmail SMTP, SendGrid (future)
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class EmailService:
    """Email service with provider abstraction"""
    
    def __init__(self):
        self.provider = os.getenv('EMAIL_PROVIDER', 'gmail')  # gmail or sendgrid
        
        # Gmail SMTP settings
        self.gmail_email = os.getenv('GMAIL_EMAIL')
        self.gmail_password = os.getenv('GMAIL_APP_PASSWORD')
        
        # SendGrid settings (for future use)
        self.sendgrid_api_key = os.getenv('SENDGRID_API_KEY')
        self.sendgrid_from_email = os.getenv('SENDGRID_FROM_EMAIL')
    
    def send_email(self, to_email: str, subject: str, html_body: str, text_body: Optional[str] = None) -> bool:
        """Send email using configured provider"""
        try:
            if self.provider == 'gmail':
                return self._send_gmail(to_email, subject, html_body, text_body)
            elif self.provider == 'sendgrid':
                return self._send_sendgrid(to_email, subject, html_body, text_body)
            else:
                logger.error(f"Unknown email provider: {self.provider}")
                return False
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _send_gmail(self, to_email: str, subject: str, html_body: str, text_body: Optional[str] = None) -> bool:
        """Send email via Gmail SMTP"""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.gmail_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add text and HTML parts
            if text_body:
                part1 = MIMEText(text_body, 'plain')
                msg.attach(part1)
            
            part2 = MIMEText(html_body, 'html')
            msg.attach(part2)
            
            # Connect to Gmail SMTP
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(self.gmail_email, self.gmail_password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Gmail SMTP error: {e}")
            return False
    
    def _send_sendgrid(self, to_email: str, subject: str, html_body: str, text_body: Optional[str] = None) -> bool:
        """Send email via SendGrid (future implementation)"""
        # TODO: Implement SendGrid when ready
        # from sendgrid import SendGridAPIClient
        # from sendgrid.helpers.mail import Mail
        logger.warning("SendGrid not yet implemented")
        return False
    
    def send_password_reset_email(self, to_email: str, reset_token: str, user_name: str) -> bool:
        """Send password reset email"""
        # For now, using a simple frontend URL. Update when you have custom domain
        reset_url = f"https://islamic-growth-1.preview.emergentagent.com/auth/reset-password?token={reset_token}"
        
        subject = "Reset Your Sabr Haus Password"
        
        html_body = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: 'Lato', Arial, sans-serif; background-color: #FAF9F6; margin: 0; padding: 20px; }}
                .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 40px; border-radius: 12px; }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .title {{ color: #6A7885; font-size: 28px; font-weight: bold; margin-bottom: 10px; }}
                .button {{ display: inline-block; background-color: #6A7885; color: white; padding: 15px 30px; text-decoration: none; border-radius: 8px; margin: 20px 0; }}
                .footer {{ color: #737373; font-size: 14px; margin-top: 30px; text-align: center; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="title">Sabr Haus</div>
                </div>
                <p>As-salamu alaykum {user_name},</p>
                <p>We received a request to reset your password. Click the button below to create a new password:</p>
                <div style="text-align: center;">
                    <a href="{reset_url}" class="button">Reset Password</a>
                </div>
                <p>Or copy and paste this link into your browser:</p>
                <p style="word-break: break-all; color: #6A7885;">{reset_url}</p>
                <p><strong>This link will expire in 1 hour.</strong></p>
                <p>If you didn't request a password reset, please ignore this email. Your password will remain unchanged.</p>
                <div class="footer">
                    <p>Sabr Haus - Your spiritual growth companion</p>
                    <p>This is an automated email. Please do not reply.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        text_body = f"""
        As-salamu alaykum {user_name},
        
        We received a request to reset your password for Sabr Haus.
        
        Click this link to reset your password:
        {reset_url}
        
        This link will expire in 1 hour.
        
        If you didn't request a password reset, please ignore this email.
        
        Sabr Haus - Your spiritual growth companion
        """
        
        return self.send_email(to_email, subject, html_body, text_body)

# Singleton instance
email_service = EmailService()
