"""
PyNet Watchdog - Notification Module
Modul untuk mengirim notifikasi email saat terjadi gangguan jaringan
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional
from datetime import datetime


class EmailNotifier:
    """Kelas untuk mengirim notifikasi email"""
    
    def __init__(self, smtp_server: str = "smtp.gmail.com", 
                 smtp_port: int = 587,
                 sender_email: str = "",
                 sender_password: str = "",
                 recipient_email: str = ""):
        """
        Inisialisasi Email Notifier
        
        Args:
            smtp_server: Alamat server SMTP
            smtp_port: Port SMTP (587 untuk TLS, 465 untuk SSL)
            sender_email: Email pengirim
            sender_password: Password email (App Password untuk Gmail)
            recipient_email: Email penerima notifikasi
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.recipient_email = recipient_email
        # Recipient email is optional for configuration, as it can be provided per-notification
        self.is_configured = bool(sender_email and sender_password)
    
    def configure(self, smtp_server: str, smtp_port: int,
                  sender_email: str, sender_password: str,
                  recipient_email: str):
        """
        Konfigurasi ulang email notifier
        
        Args:
            smtp_server: Alamat server SMTP
            smtp_port: Port SMTP
            sender_email: Email pengirim
            sender_password: Password email
            recipient_email: Email penerima
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.recipient_email = recipient_email
        # Recipient email is optional for configuration
        self.is_configured = bool(sender_email and sender_password)
    
    def send_notification(self, subject: str, body: str) -> bool:
        """
        Kirim email notifikasi
        
        Args:
            subject: Subject email
            body: Isi email
            
        Returns:
            bool: True jika berhasil, False jika gagal
        """
        if not self.is_configured:
            print("Email notifier belum dikonfigurasi")
            return False
        
        try:
            # Buat message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = self.sender_email
            message["To"] = self.recipient_email
            
            # Tambahkan body HTML
            html_body = self._create_html_body(subject, body)
            
            part1 = MIMEText(body, "plain")
            part2 = MIMEText(html_body, "html")
            
            message.attach(part1)
            message.attach(part2)
            
            # Kirim email
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(self.sender_email, self.sender_password)
                server.sendmail(self.sender_email, self.recipient_email, message.as_string())
            
            print(f"Email notifikasi berhasil dikirim ke {self.recipient_email}")
            return True
            
        except smtplib.SMTPAuthenticationError:
            print("Error: Gagal autentikasi email. Periksa email dan password.")
            return False
        except smtplib.SMTPException as e:
            print(f"Error SMTP: {e}")
            return False
        except Exception as e:
            print(f"Error mengirim email: {e}")
            return False
    
    def _create_html_body(self, subject: str, body: str, alert_type: str = "alert") -> str:
        """
        Buat HTML body untuk email dengan format yang lebih profesional
        
        Args:
            subject: Subject email
            body: Isi email text
            alert_type: Tipe alert (alert, warning, info, success)
            
        Returns:
            str: HTML body
        """
        # Tentukan warna header berdasarkan tipe alert
        header_colors = {
            "alert": "#e74c3c",      # Merah untuk OFFLINE/CRITICAL
            "warning": "#f39c12",    # Kuning untuk WARNING
            "info": "#3498db",       # Biru untuk INFO
            "success": "#27ae60"     # Hijau untuk SUCCESS/ONLINE
        }
        header_color = header_colors.get(alert_type, "#e74c3c")
        
        # Tentukan emoji berdasarkan tipe
        emoji_map = {
            "alert": "🔴",
            "warning": "🟡", 
            "info": "🔵",
            "success": "🟢"
        }
        emoji = emoji_map.get(alert_type, "🔔")
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #1a1a2e;
            padding: 20px;
            margin: 0;
        }}
        .container {{
            background-color: #16213e;
            border-radius: 12px;
            max-width: 600px;
            margin: 0 auto;
            overflow: hidden;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}
        .header {{
            background: linear-gradient(135deg, {header_color}, {header_color}dd);
            color: white;
            padding: 25px;
            text-align: center;
        }}
        .header h2 {{
            margin: 0;
            font-size: 24px;
            font-weight: 600;
        }}
        .divider {{
            color: #4a5568;
            text-align: center;
            padding: 10px 20px;
            font-family: monospace;
            background-color: #0f3460;
            letter-spacing: 2px;
        }}
        .content {{
            padding: 25px;
            color: #e2e8f0;
            line-height: 1.8;
        }}
        .section-title {{
            color: #60a5fa;
            font-size: 14px;
            font-weight: 600;
            margin: 20px 0 10px 0;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .detail-box {{
            background-color: #0f3460;
            border-radius: 8px;
            padding: 15px;
            margin: 10px 0;
            border-left: 4px solid {header_color};
        }}
        .detail-row {{
            display: flex;
            padding: 8px 0;
            border-bottom: 1px solid #1a1a2e;
        }}
        .detail-row:last-child {{
            border-bottom: none;
        }}
        .detail-label {{
            color: #94a3b8;
            width: 140px;
            font-size: 13px;
        }}
        .detail-value {{
            color: #f1f5f9;
            font-weight: 500;
        }}
        .status-offline {{
            color: #ef4444;
            font-weight: bold;
        }}
        .status-warning {{
            color: #f59e0b;
            font-weight: bold;
        }}
        .status-online {{
            color: #22c55e;
            font-weight: bold;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin: 15px 0;
        }}
        .stat-item {{
            background-color: #0f3460;
            border-radius: 8px;
            padding: 12px;
            text-align: center;
        }}
        .stat-label {{
            color: #94a3b8;
            font-size: 11px;
            text-transform: uppercase;
        }}
        .stat-value {{
            color: #f1f5f9;
            font-size: 18px;
            font-weight: bold;
            margin-top: 5px;
        }}
        .message-box {{
            background-color: #fef3c7;
            border: 1px solid #f59e0b;
            border-radius: 8px;
            padding: 15px;
            margin: 20px 0;
            color: #92400e;
        }}
        .footer {{
            background-color: #0f3460;
            padding: 20px;
            text-align: center;
            color: #64748b;
            font-size: 12px;
        }}
        .footer-divider {{
            color: #4a5568;
            margin-bottom: 10px;
            font-family: monospace;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>{emoji} PyNet Watchdog Alert</h2>
        </div>
        <div class="divider">──────────────────────────────────</div>
        <div class="content">
            <p style="text-align: center; color: #94a3b8; margin-bottom: 20px;">
                Terdeteksi gangguan pada jaringan yang dipantau.
            </p>
            
            <div class="section-title">📋 Detail Gangguan</div>
            <div class="detail-box">
                {body.replace(chr(10), '<br>')}
            </div>
            
            <div class="message-box">
                <strong>⚠️ Mohon segera periksa kondisi jaringan Anda.</strong>
            </div>
        </div>
        <div class="footer">
            <div class="footer-divider">──────────────────────────────────</div>
            <p>Notifikasi ini dikirim secara otomatis oleh PyNet Watchdog.</p>
            <p>Waktu: {timestamp}</p>
        </div>
    </div>
</body>
</html>
        """
    
    def send_network_alert(self, alert_data: Dict, recipient_email: str = None) -> bool:
        """
        Kirim alert gangguan jaringan
        
        Args:
            alert_data: Data alert dari network monitor
            recipient_email: Email penerima (opsional, gunakan default jika tidak ada)
            
        Returns:
            bool: True jika berhasil
        """
        host = alert_data.get("host", "Unknown")
        status = alert_data.get("status", "Unknown")
        issue_type = alert_data.get("issue_type", "Unknown")
        issue_message = alert_data.get("issue_message", "No details")
        timestamp = alert_data.get("timestamp", datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
        # Tentukan alert_type untuk warna header
        if issue_type == "CONNECTION_LOST":
            subject = f"🔴 ALERT: Koneksi Terputus - {host}"
            alert_type = "alert"
        elif issue_type == "HIGH_LATENCY":
            subject = f"🟡 WARNING: Latency Tinggi - {host}"
            alert_type = "warning"
        elif issue_type == "HIGH_PACKET_LOSS":
            subject = f"🟡 WARNING: Packet Loss Tinggi - {host}"
            alert_type = "warning"
        else:
            subject = f"⚠️ Network Alert - {host}"
            alert_type = "alert"
        
        # Format latency values
        min_lat = alert_data.get('min_latency')
        max_lat = alert_data.get('max_latency')
        avg_lat = alert_data.get('avg_latency')
        pkt_loss = alert_data.get('packet_loss')
        
        min_lat_str = f"{min_lat:.1f}" if min_lat is not None else "N/A"
        max_lat_str = f"{max_lat:.1f}" if max_lat is not None else "N/A"
        avg_lat_str = f"{avg_lat:.1f}" if avg_lat is not None else "N/A"
        pkt_loss_str = f"{pkt_loss:.1f}" if pkt_loss is not None else "N/A"
        
        # Buat body dengan format yang rapi
        body = f"""
Detail Gangguan:
════════════════════════════════
Host/IP      : {host}
Status       : {status}
Jenis        : {issue_type}
Pesan        : {issue_message}
Waktu        : {timestamp}

Statistik:
────────────────────────────────
• Latency Min  : {min_lat_str} ms
• Latency Max  : {max_lat_str} ms
• Latency Avg  : {avg_lat_str} ms
• Packet Loss  : {pkt_loss_str}%
"""
        
        # Kirim dengan alert_type untuk warna yang sesuai
        return self._send_notification_with_type(subject, body, alert_type, recipient_email)
    
    def _send_notification_with_type(self, subject: str, body: str, alert_type: str = "alert", recipient_email: str = None) -> bool:
        """
        Kirim email notifikasi dengan tipe alert tertentu dan retry logic
        """
        if not self.is_configured:
            print("Email notifier belum dikonfigurasi")
            return False
        
        # Gunakan recipient_email yang diberikan, atau default
        target_email = recipient_email if recipient_email else self.recipient_email
        
        if not target_email:
            print("Tidak ada email penerima yang valid")
            return False
            
        # Support multiple emails formatted as "email1, email2"
        recipients = [e.strip() for e in target_email.split(",") if e.strip()]
        if not recipients:
             print("Format email penerima tidak valid")
             return False
        
        # Retry mechanism
        max_retries = 3
        import time
        
        for attempt in range(max_retries):
            try:
                import uuid
                from email.utils import formatdate, make_msgid
                
                message = MIMEMultipart("alternative")
                message["Subject"] = subject
                message["From"] = self.sender_email
                message["To"] = ", ".join(recipients)
                
                # Add unique headers to improve deliverability and prevent spam filtering
                message["Message-ID"] = make_msgid(domain=self.sender_email.split("@")[1] if "@" in self.sender_email else "pynetwatchdog.local")
                message["Date"] = formatdate(localtime=True)
                message["X-Mailer"] = "PyNet Watchdog"
                
                # Buat HTML body dengan alert_type
                html_body = self._create_html_body(subject, body, alert_type)
                
                part1 = MIMEText(body, "plain")
                part2 = MIMEText(html_body, "html")
                
                message.attach(part1)
                message.attach(part2)
                
                context = ssl.create_default_context()
                
                with smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=30) as server: # Added timeout
                    server.ehlo()
                    server.starttls(context=context)
                    server.ehlo()
                    server.login(self.sender_email, self.sender_password)
                    server.sendmail(self.sender_email, recipients, message.as_string())
                
                print(f"Email notifikasi berhasil dikirim ke {', '.join(recipients)}")
                return True
                
            except Exception as e:
                print(f"Percobaan {attempt+1}/{max_retries} gagal: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(2) # Tunggu 2 detik sebelum retry
                else:
                    print(f"Gagal mengirim email setelah {max_retries} percobaan.")
                    return False
    
    def test_connection(self) -> bool:
        """
        Test koneksi email
        
        Returns:
            bool: True jika koneksi berhasil
        """
        if not self.is_configured:
            return False
        
        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(self.sender_email, self.sender_password)
            return True
        except Exception as e:
            print(f"Test connection failed: {e}")
            return False


class NotificationManager:
    """Kelas untuk mengelola notifikasi dengan cooldown"""
    
    def __init__(self, email_notifier: Optional[EmailNotifier] = None,
                 cooldown_seconds: int = 60):
        """
        Inisialisasi Notification Manager
        
        Args:
            email_notifier: Instance EmailNotifier
            cooldown_seconds: Waktu cooldown antar notifikasi untuk host yang sama (default: 5 menit)
        """
        self.email_notifier = email_notifier
        self.cooldown_seconds = cooldown_seconds
        self.last_notification: Dict[str, datetime] = {}
    
    def should_notify(self, host: str) -> bool:
        """
        Cek apakah boleh mengirim notifikasi untuk host tertentu
        
        Args:
            host: Alamat IP atau hostname
            
        Returns:
            bool: True jika boleh mengirim notifikasi
        """
        if host not in self.last_notification:
            return True
        
        elapsed = (datetime.now() - self.last_notification[host]).total_seconds()
        return elapsed >= self.cooldown_seconds
    
    def notify(self, alert_data: Dict, recipient_email: str = None) -> bool:
        """
        Kirim notifikasi jika memenuhi syarat
        
        Args:
            alert_data: Data alert dari network monitor
            recipient_email: Email penerima spesifik (opsional)
            
        Returns:
            bool: True jika notifikasi berhasil dikirim
        """
        host = alert_data.get("host", "")
        
        if not self.should_notify(host):
            print(f"Notifikasi untuk {host} dalam cooldown")
            return False
        
        if self.email_notifier and self.email_notifier.is_configured:
            success = self.email_notifier.send_network_alert(alert_data, recipient_email)
            if success:
                self.last_notification[host] = datetime.now()
            return success
        
        print("Email notifier tidak tersedia atau belum dikonfigurasi")
        return False
    
    def reset_cooldown(self, host: str = None):
        """
        Reset cooldown untuk host tertentu atau semua host
        
        Args:
            host: Alamat IP atau hostname (None untuk reset semua)
        """
        if host:
            self.last_notification.pop(host, None)
        else:
            self.last_notification.clear()


if __name__ == "__main__":
    # Test notification module
    print("Email Notifier Test")
    print("=" * 50)
    
    # Contoh konfigurasi (ganti dengan kredensial asli untuk test)
    notifier = EmailNotifier(
        smtp_server="smtp.gmail.com",
        smtp_port=587,
        sender_email="",  # Isi dengan email Anda
        sender_password="",  # Isi dengan App Password
        recipient_email=""  # Isi dengan email penerima
    )
    
    print(f"Email configured: {notifier.is_configured}")
    
    # Test data alert
    test_alert = {
        "host": "192.168.1.1",
        "status": "OFFLINE",
        "issue_type": "CONNECTION_LOST",
        "issue_message": "Host tidak dapat dijangkau",
        "timestamp": "2024-01-01 12:00:00",
        "min_latency": None,
        "max_latency": None,
        "avg_latency": None,
        "packet_loss": 100.0
    }
    
    print("\nTest alert data:")
    for key, value in test_alert.items():
        print(f"  {key}: {value}")
