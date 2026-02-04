
"""
PyNet Watchdog - Main Application
Aplikasi Desktop untuk Monitoring Jaringan dengan GUI Tkinter
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
from datetime import datetime
from typing import Dict, Optional

from config import Config
from network_monitor import NetworkMonitor, ConnectionChecker
from notification import EmailNotifier, NotificationManager
from logger import NetworkLogger


class PyNetWatchdog:
    """Aplikasi utama PyNet Watchdog"""
    
    def __init__(self, root: tk.Tk):
        """
        Inisialisasi aplikasi
        
        Args:
            root: Tkinter root window
        """
        self.root = root
        self.root.title("PyNet Watchdog - Network Monitoring System")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Inisialisasi komponen
        self.config = Config()
        self.monitor = NetworkMonitor()
        self.logger = NetworkLogger(self.config.get("log_file", "network_log.txt"))
        self.email_notifier = EmailNotifier()
        self.notification_manager = NotificationManager(self.email_notifier)
        
        # Load email config - selalu konfigurasi agar siap digunakan
        email_config = self.config.get_email_config()
        self.email_notifier.configure(
            email_config.get("smtp_server", "smtp.gmail.com"),
            email_config.get("smtp_port", 587),
            email_config.get("sender_email", ""),
            email_config.get("sender_password", ""),
            email_config.get("recipient_email", "")
        )
        
        # Log status email
        if email_config.get("enabled") and self.email_notifier.is_configured:
            print(f"Email notifications ENABLED - Sender: {email_config.get('sender_email')}")
        
        # State variables
        self.is_monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.host_status: Dict[str, Dict] = {}
        
        # Setup GUI
        self._setup_styles()
        self._create_widgets()
        self._update_target_list()
        
        # Bind close event
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Log startup
        self._add_log_message("PyNet Watchdog started", "INFO")
    
    def _setup_styles(self):
        """Setup custom styles"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Custom colors
        self.colors = {
            "online": "#27ae60",
            "offline": "#e74c3c", 
            "warning": "#f39c12",
            "bg": "#2c3e50",
            "fg": "#ecf0f1",
            "accent": "#3498db"
        }
        
        # Configure styles
        style.configure("TFrame", background=self.colors["bg"])
        style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["fg"])
        style.configure("TButton", padding=10)
        style.configure("Header.TLabel", font=("Helvetica", 16, "bold"))
        style.configure("Status.TLabel", font=("Helvetica", 12))
        style.configure("Online.TLabel", foreground=self.colors["online"])
        style.configure("Offline.TLabel", foreground=self.colors["offline"])
        style.configure("Warning.TLabel", foreground=self.colors["warning"])
    
    def _create_widgets(self):
        """Buat semua widget GUI"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Header
        self._create_header(main_frame)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Create tabs
        self._create_dashboard_tab()
        self._create_settings_tab()
        self._create_log_tab()
        self._create_about_tab()
    
    def _create_header(self, parent):
        """Buat header dengan kontrol utama"""
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Title
        title_label = ttk.Label(
            header_frame, 
            text="🔍 PyNet Watchdog",
            style="Header.TLabel"
        )
        title_label.pack(side=tk.LEFT)
        
        # Control buttons
        control_frame = ttk.Frame(header_frame)
        control_frame.pack(side=tk.RIGHT)
        
        self.start_btn = ttk.Button(
            control_frame,
            text="▶ Start Monitoring",
            command=self._toggle_monitoring
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        # Internet status
        self.internet_status_label = ttk.Label(
            control_frame,
            text="● Checking...",
            style="Status.TLabel"
        )
        self.internet_status_label.pack(side=tk.LEFT, padx=10)
        
        # Check internet status
        self._check_internet_status()
    
    def _create_dashboard_tab(self):
        """Buat tab dashboard"""
        dashboard_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(dashboard_frame, text="📊 Dashboard")
        
        # Top section - Add target
        add_frame = ttk.LabelFrame(dashboard_frame, text="Add Target IP", padding="10")
        add_frame.pack(fill=tk.X, pady=(0, 10))
        
        # IP Address input
        ip_frame = ttk.Frame(add_frame)
        ip_frame.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(ip_frame, text="IP Address:").pack(anchor=tk.W)
        self.target_entry = ttk.Entry(ip_frame, width=20)
        self.target_entry.pack()
        self.target_entry.insert(0, "e.g., 192.168.1.1")
        self.target_entry.bind("<FocusIn>", lambda e: self.target_entry.delete(0, tk.END) if self.target_entry.get().startswith("e.g.") else None)
        
        # Owner Email input
        email_frame = ttk.Frame(add_frame)
        email_frame.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(email_frame, text="Owner Email:").pack(anchor=tk.W)
        self.email_entry = ttk.Entry(email_frame, width=25)
        self.email_entry.pack()
        self.email_entry.insert(0, "e.g., owner@email.com")
        self.email_entry.bind("<FocusIn>", lambda e: self.email_entry.delete(0, tk.END) if self.email_entry.get().startswith("e.g.") else None)
        
        # Name/Description input
        name_frame = ttk.Frame(add_frame)
        name_frame.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(name_frame, text="Name (optional):").pack(anchor=tk.W)
        self.name_entry = ttk.Entry(name_frame, width=15)
        self.name_entry.pack()
        self.name_entry.insert(0, "e.g., Router")
        self.name_entry.bind("<FocusIn>", lambda e: self.name_entry.delete(0, tk.END) if self.name_entry.get().startswith("e.g.") else None)
        
        # Buttons frame
        btn_frame = ttk.Frame(add_frame)
        btn_frame.pack(side=tk.LEFT, padx=5)
        ttk.Label(btn_frame, text=" ").pack()  # Spacer
        add_btn = ttk.Button(btn_frame, text="+ Add", command=self._add_target)
        add_btn.pack(side=tk.LEFT, padx=2)
        
        remove_btn = ttk.Button(btn_frame, text="- Remove", command=self._remove_target)
        remove_btn.pack(side=tk.LEFT, padx=2)
        
        # Target list with status
        list_frame = ttk.LabelFrame(dashboard_frame, text="Monitored Targets", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        # Treeview for targets - dengan kolom email
        columns = ("IP Address", "Name", "Owner Email", "Status", "Latency", "Packet Loss", "Last Check")
        self.target_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=10)
        
        # Configure columns
        self.target_tree.heading("IP Address", text="IP Address")
        self.target_tree.column("IP Address", width=120, anchor=tk.W)
        
        self.target_tree.heading("Name", text="Name")
        self.target_tree.column("Name", width=80, anchor=tk.W)
        
        self.target_tree.heading("Owner Email", text="Owner Email")
        self.target_tree.column("Owner Email", width=150, anchor=tk.W)
        
        self.target_tree.heading("Status", text="Status")
        self.target_tree.column("Status", width=80, anchor=tk.CENTER)
        
        self.target_tree.heading("Latency", text="Latency")
        self.target_tree.column("Latency", width=80, anchor=tk.CENTER)
        
        self.target_tree.heading("Packet Loss", text="Packet Loss")
        self.target_tree.column("Packet Loss", width=80, anchor=tk.CENTER)
        
        self.target_tree.heading("Last Check", text="Last Check")
        self.target_tree.column("Last Check", width=130, anchor=tk.CENTER)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.target_tree.yview)
        self.target_tree.configure(yscrollcommand=scrollbar.set)
        
        self.target_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind double-click event untuk manual email
        self.target_tree.bind("<Double-1>", self._on_target_double_click)
        
        # Statistics frame
        stats_frame = ttk.LabelFrame(dashboard_frame, text="Statistics", padding="10")
        stats_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.stats_labels = {}
        stats = [("Total Targets", "0"), ("Online", "0"), ("Offline", "0"), ("Warnings", "0")]
        
        for i, (label, value) in enumerate(stats):
            frame = ttk.Frame(stats_frame)
            frame.pack(side=tk.LEFT, expand=True, fill=tk.X)
            
            ttk.Label(frame, text=label, style="Status.TLabel").pack()
            self.stats_labels[label] = ttk.Label(frame, text=value, font=("Helvetica", 20, "bold"))
            self.stats_labels[label].pack()
    
    def _create_settings_tab(self):
        """Buat tab settings dengan layout responsive grid"""
        # Create outer frame with scrollbar
        outer_frame = ttk.Frame(self.notebook)
        self.notebook.add(outer_frame, text="⚙️ Settings")
        
        canvas = tk.Canvas(outer_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer_frame, orient="vertical", command=canvas.yview)
        settings_frame = ttk.Frame(canvas, padding="20")
        
        # Configure scroll/canvas resizing
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
            
        settings_frame.bind("<Configure>", on_frame_configure)
        
        # Window in canvas
        frame_id = canvas.create_window((0, 0), window=settings_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Bind canvas resize to update frame width
        def on_canvas_configure(event):
             canvas.itemconfig(frame_id, width=event.width)
        canvas.bind("<Configure>", on_canvas_configure)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Enable mousewheel
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", on_mousewheel)

        # --- LAYOUT CONFIGURATION ---
        settings_frame.columnconfigure(0, weight=1)
        settings_frame.columnconfigure(1, weight=1)

        # 1. MONITORING SETTINGS (Top - Full Width)
        monitor_frame = ttk.LabelFrame(settings_frame, text="Monitoring Settings", padding="15")
        monitor_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=5, pady=(0, 15))
        
        # Horizontal layout for monitoring
        monitor_frame.columnconfigure(1, weight=1)
        monitor_frame.columnconfigure(3, weight=1)
        monitor_frame.columnconfigure(5, weight=1)

        # Check Interval
        ttk.Label(monitor_frame, text="Check Interval (s):").grid(row=0, column=0, sticky="w")
        self.interval_var = tk.StringVar(value=str(self.config.get("interval", 5)))
        ttk.Spinbox(monitor_frame, from_=1, to=300, textvariable=self.interval_var, width=8).grid(row=0, column=1, sticky="w", padx=(5, 20))
        
        # Latency
        ttk.Label(monitor_frame, text="Latency Limit (ms):").grid(row=0, column=2, sticky="w")
        self.latency_var = tk.StringVar(value=str(self.config.get("latency_threshold", 200)))
        ttk.Spinbox(monitor_frame, from_=50, to=2000, textvariable=self.latency_var, width=8).grid(row=0, column=3, sticky="w", padx=(5, 20))
        
        # Packet Loss
        ttk.Label(monitor_frame, text="Packet Loss Limit (%):").grid(row=0, column=4, sticky="w")
        self.packetloss_var = tk.StringVar(value=str(self.config.get("packet_loss_threshold", 20)))
        ttk.Spinbox(monitor_frame, from_=0, to=100, textvariable=self.packetloss_var, width=8).grid(row=0, column=5, sticky="w", padx=5)

        # 2. AUTOMATIC EMAIL (Left Column)
        email_frame = ttk.LabelFrame(settings_frame, text="Automatic Notifications", padding="15")
        email_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        email_frame.columnconfigure(1, weight=1)

        # Enable Checkbox
        self.email_enabled_var = tk.BooleanVar(value=self.config.get_email_config().get("enabled", False))
        ttk.Checkbutton(email_frame, text="Enable Email Alerts", variable=self.email_enabled_var).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        # Email Fields
        rows = [
            ("SMTP Server:", "smtp_server", "smtp.gmail.com", False),
            ("SMTP Port:", "smtp_port", "587", False),
            ("Sender Email:", "sender_email", "", False),
            ("App Password:", "sender_password", "", True),
            ("Default Recipient:", "recipient_email", "", False)
        ]
        
        for i, (label, key, default, is_pass) in enumerate(rows):
            ttk.Label(email_frame, text=label).grid(row=i+1, column=0, sticky="w", pady=5)
            var = tk.StringVar(value=str(self.config.get_email_config().get(key, default)))
            entry = ttk.Entry(email_frame, textvariable=var, show="*" if is_pass else "")
            entry.grid(row=i+1, column=1, sticky="ew", padx=(10, 0))
            
            # Re-map variables
            if key == "smtp_server": self.smtp_server_var = var
            elif key == "smtp_port": self.smtp_port_var = var
            elif key == "sender_email": self.sender_email_var = var
            elif key == "sender_password": self.sender_password_var = var
            elif key == "recipient_email": self.recipient_email_var = var

        ttk.Button(email_frame, text="Test Connection", command=self._test_email).grid(row=7, column=0, columnspan=2, pady=15, sticky="ew")

        # 3. MANUAL EMAIL (Right Column)
        manual_frame = ttk.LabelFrame(settings_frame, text="Manual Email Tool", padding="15")
        manual_frame.grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
        manual_frame.columnconfigure(1, weight=1)
        
        ttk.Label(manual_frame, text="Double-click target in Dashboard to fill", font=("Segoe UI", 9, "italic")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        
        ttk.Label(manual_frame, text="Target IP:", state="disabled").grid(row=1, column=0, sticky="w")
        self.manual_ip_var = tk.StringVar()
        ttk.Entry(manual_frame, textvariable=self.manual_ip_var, state="readonly").grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(manual_frame, text="Target Name:", state="disabled").grid(row=2, column=0, sticky="w")
        self.manual_name_var = tk.StringVar()
        ttk.Entry(manual_frame, textvariable=self.manual_name_var, state="readonly").grid(row=2, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        # Status field (Added for double-click handler)
        ttk.Label(manual_frame, text="Status:", state="disabled").grid(row=3, column=0, sticky="w")
        self.manual_status_var = tk.StringVar()
        self.manual_status_label = ttk.Label(manual_frame, textvariable=self.manual_status_var, font=("Segoe UI", 9, "bold"))
        self.manual_status_label.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=5)
        
        ttk.Label(manual_frame, text="Owner Email:").grid(row=4, column=0, sticky="w")
        self.manual_email_var = tk.StringVar()
        ttk.Entry(manual_frame, textvariable=self.manual_email_var).grid(row=4, column=1, sticky="ew", padx=(10, 0), pady=5)
        
        ttk.Label(manual_frame, text="Message:").grid(row=5, column=0, sticky="nw", pady=5)
        self.manual_message_text = tk.Text(manual_frame, height=5, width=30, font=("Segoe UI", 9))
        self.manual_message_text.grid(row=5, column=1, sticky="ew", padx=(10, 0), pady=5)
        self.manual_message_text.insert("1.0", "Mohon periksa status perangkat Anda.")
        
        btn_box = ttk.Frame(manual_frame)
        btn_box.grid(row=6, column=0, columnspan=2, pady=15, sticky="ew")
        
        ttk.Button(btn_box, text="Send Email", command=self._send_manual_email).pack(side="right")
        ttk.Button(btn_box, text="Clear", command=self._clear_manual_email_form).pack(side="right", padx=5)

        # 4. SAVE BUTTON (Bottom)
        save_btn = ttk.Button(settings_frame, text="💾 SAVE ALL SETTINGS", command=self._save_settings)
        save_btn.grid(row=2, column=0, columnspan=2, pady=20, sticky="e", ipady=5, ipadx=20)
    
    def _create_log_tab(self):
        """Buat tab log"""
        log_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(log_frame, text="📝 Log")
        
        # Log controls
        control_frame = ttk.Frame(log_frame)
        control_frame.pack(fill=tk.X, pady=(0, 10))
        
        clear_btn = ttk.Button(control_frame, text="Clear Log Display", command=self._clear_log_display)
        clear_btn.pack(side=tk.LEFT)
        
        export_btn = ttk.Button(control_frame, text="Export to JSON", command=self._export_log)
        export_btn.pack(side=tk.LEFT, padx=5)
        
        # Log text area
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            width=80, 
            height=20,
            font=("Consolas", 10)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure tags for colors
        self.log_text.tag_configure("INFO", foreground="#3498db")
        self.log_text.tag_configure("ONLINE", foreground="#27ae60")
        self.log_text.tag_configure("OFFLINE", foreground="#e74c3c")
        self.log_text.tag_configure("WARNING", foreground="#f39c12")
    
    def _create_about_tab(self):
        """Buat tab about"""
        about_frame = ttk.Frame(self.notebook, padding="20")
        self.notebook.add(about_frame, text="ℹ️ About")
        
        # Title
        title = ttk.Label(
            about_frame,
            text="PyNet Watchdog",
            font=("Helvetica", 24, "bold")
        )
        title.pack(pady=10)
        
        subtitle = ttk.Label(
            about_frame,
            text="Sistem Pemantauan Koneksi dan Notifikasi Gangguan Jaringan Otomatis",
            font=("Helvetica", 12)
        )
        subtitle.pack()
        
        # Info
        info_text = """
        Nama Mahasiswa: Mochammad Fauzi Nur Fadillah
        NIM: 714240032
        Mata Kuliah: Network Programming
        Dosen Pengampu: MUHAMMAD YUSRIL HELMI SETIAWAN, S.Kom., M.Kom.
        Semester/Tahun: 2025/2026 Ganjil
        
        Fitur Utama:
        • Monitoring status koneksi jaringan (online/offline)
        • Pengukuran latency jaringan
        • Deteksi packet loss
        • Pencatatan log gangguan jaringan
        • Pengiriman notifikasi otomatis saat terjadi gangguan
        
        Teknologi:
        • Bahasa: Python
        • Library: socket, ping3, psutil, smtplib
        • Platform: Desktop
        • GUI: Tkinter
        """
        
        info_label = ttk.Label(
            about_frame,
            text=info_text,
            justify=tk.LEFT,
            font=("Helvetica", 10)
        )
        info_label.pack(pady=20)
    
    def _toggle_monitoring(self):
        """Toggle monitoring on/off"""
        if self.is_monitoring:
            self._stop_monitoring()
        else:
            self._start_monitoring()
    
    def _start_monitoring(self):
        """Mulai monitoring"""
        targets = self.config.get_targets()
        if not targets:
            messagebox.showwarning("Warning", "Tidak ada target IP untuk dipantau. Tambahkan target terlebih dahulu.")
            return
        
        self.is_monitoring = True
        self.start_btn.configure(text="⏹ Stop Monitoring")
        self._add_log_message("Monitoring started", "INFO")
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def _stop_monitoring(self):
        """Hentikan monitoring"""
        self.is_monitoring = False
        self.start_btn.configure(text="▶ Start Monitoring")
        self._add_log_message("Monitoring stopped", "INFO")
    
    def _monitor_loop(self):
        """Loop monitoring di thread terpisah"""
        while self.is_monitoring:
            targets = self.config.get_targets()
            interval = int(self.interval_var.get())
            latency_threshold = int(self.latency_var.get())
            packet_loss_threshold = int(self.packetloss_var.get())
            
            for target in targets:
                if not self.is_monitoring:
                    break
                
                # Check connection
                result = self.monitor.check_connection_status(
                    target, 
                    latency_threshold, 
                    packet_loss_threshold
                )
                
                # Update status
                self.host_status[target] = result
                
                # Log result
                self.logger.log_from_result(result)
                
                # Update GUI
                self.root.after(0, self._update_target_status, target, result)
                
                # Send notification to owner if there's an issue
                if result["status"] != "ONLINE" and self.email_enabled_var.get():
                    # Dapatkan email pemilik IP
                    owner_email = self.config.get_target_email(target)
                    if owner_email:
                        # Kirim email ke pemilik IP
                        try:
                            success = self.notification_manager.notify(result, owner_email)
                            if success:
                                self.root.after(0, lambda t=target, e=owner_email: self._add_log_message(f"📧 Email sent to {e} for {t}", "INFO"))
                            else:
                                self.root.after(0, lambda t=target: self._add_log_message(f"⚠️ Failed to send email for {t} (cooldown/error)", "WARNING"))
                        except Exception as e:
                            self.root.after(0, lambda t=target, err=str(e): self._add_log_message(f"❌ Email error for {t}: {err}", "WARNING"))
                    else:
                        # Jika tidak ada email pemilik, skip
                        self.root.after(0, lambda t=target: self._add_log_message(f"No owner email for {t}, skipped", "WARNING"))
            
            # Update statistics
            self.root.after(0, self._update_statistics)
            
            # Wait for interval
            for _ in range(interval * 10):
                if not self.is_monitoring:
                    break
                time.sleep(0.1)
    
    def _update_target_status(self, target: str, result: Dict):
        """Update status target di treeview"""
        status = result.get("status", "Unknown")
        latency = result.get("avg_latency")
        packet_loss = result.get("packet_loss")
        timestamp = result.get("timestamp", "")
        
        latency_str = f"{latency:.1f} ms" if latency else "N/A"
        packet_loss_str = f"{packet_loss:.1f}%" if packet_loss is not None else "N/A"
        
        # Get target info for name and email
        target_info = self.config.get_target_info(target)
        name = target_info.get("name", "") if target_info else ""
        email = target_info.get("email", "") if target_info else ""
        
        # Find and update existing item
        for item in self.target_tree.get_children():
            if self.target_tree.item(item)["values"][0] == target:
                # Columns: IP Address, Name, Owner Email, Status, Latency, Packet Loss, Last Check
                self.target_tree.item(item, values=(target, name, email, status, latency_str, packet_loss_str, timestamp))
                
                # Update row color based on status
                if status == "ONLINE":
                    self.target_tree.item(item, tags=("online",))
                elif status == "OFFLINE":
                    self.target_tree.item(item, tags=("offline",))
                else:
                    self.target_tree.item(item, tags=("warning",))
                break
        
        # Add log message for issues
        if status != "ONLINE":
            self._add_log_message(f"{target}: {result.get('issue_message', 'Unknown issue')}", status)
        else:
            self._add_log_message(f"{target}: Online (Latency: {latency_str})", "ONLINE")
        
        # Configure tag colors
        self.target_tree.tag_configure("online", foreground=self.colors["online"])
        self.target_tree.tag_configure("offline", foreground=self.colors["offline"])
        self.target_tree.tag_configure("warning", foreground=self.colors["warning"])
    
    def _update_statistics(self):
        """Update statistik dashboard"""
        online = sum(1 for s in self.host_status.values() if s.get("status") == "ONLINE")
        offline = sum(1 for s in self.host_status.values() if s.get("status") == "OFFLINE")
        warning = sum(1 for s in self.host_status.values() if s.get("status") == "WARNING")
        total = len(self.host_status)
        
        self.stats_labels["Total Targets"].configure(text=str(total))
        self.stats_labels["Online"].configure(text=str(online), foreground=self.colors["online"])
        self.stats_labels["Offline"].configure(text=str(offline), foreground=self.colors["offline"])
        self.stats_labels["Warnings"].configure(text=str(warning), foreground=self.colors["warning"])
    
    def _add_target(self):
        """Tambah target IP baru dengan email pemilik"""
        target = self.target_entry.get().strip()
        email = self.email_entry.get().strip()
        name = self.name_entry.get().strip()
        
        # Bersihkan placeholder
        if email.startswith("e.g."):
            email = ""
        if name.startswith("e.g."):
            name = ""
        
        if not target or target.startswith("e.g."):
            messagebox.showwarning("Warning", "Masukkan alamat IP yang valid")
            return
        
        # Validasi format email sederhana (jika diisi)
        if email and "@" not in email:
            messagebox.showwarning("Warning", "Format email tidak valid")
            return
        
        self.config.add_target(target, email, name)
        self.config.save()
        self._update_target_list()
        
        # Clear entries
        self.target_entry.delete(0, tk.END)
        self.email_entry.delete(0, tk.END)
        self.name_entry.delete(0, tk.END)
        
        # Set placeholder kembali
        self.target_entry.insert(0, "e.g., 192.168.1.1")
        self.email_entry.insert(0, "e.g., owner@email.com")
        self.name_entry.insert(0, "e.g., Router")
        
        # Reset cooldown agar notifikasi bisa langsung dikirim
        self.notification_manager.reset_cooldown(target)
        
        # Trigger immediate check in a separate thread
        threading.Thread(target=self._check_and_notify_immediate, args=(target,), daemon=True).start()
        
        log_msg = f"Added target: {target}"
        if email:
            log_msg += f" (Email: {email})"
        if name:
            log_msg += f" [{name}]"
        self._add_log_message(log_msg, "INFO")
    
    def _check_all_targets_startup(self):
        """
        Check all targets immediately on startup.
        """
        targets = self.config.get_targets()
        if not targets:
            return

        self._add_log_message(f"Startup: Checking {len(targets)} targets immediately...", "INFO")
        
        # Launch check for each target in separate threads or a sequence 
        # Using separate threads might spam SMTP, so we can use a loop in one thread
        threading.Thread(target=self._startup_check_loop, args=(targets,), daemon=True).start()

    def _startup_check_loop(self, targets):
        """Background loop for startup check"""
        for target in targets:
            # Check individually
            self.notification_manager.reset_cooldown(target) # Ensure we can notify
            self._check_and_notify_immediate(target)
            time.sleep(4) # Delay to prevent massive spam/rate limiting (Gmail throttling)
    
    def _check_and_notify_immediate(self, target: str):
        """
        Check target immediately after adding and notify if needed.
        This runs in a separate thread to provide instant feedback.
        """
        self._add_log_message(f"Performing immediate check for {target}...", "INFO")
        
        latency_threshold = int(self.latency_var.get())
        packet_loss_threshold = int(self.packetloss_var.get())
        
        # Check connection
        result = self.monitor.check_connection_status(
            target, 
            latency_threshold, 
            packet_loss_threshold
        )
        
        # Update status in memory (GUI will be updated by main loop eventually, but we can update here too safely via after)
        self.host_status[target] = result
        self.root.after(0, self._update_target_status, target, result)
        
        # Send notification if needed
        if result["status"] != "ONLINE" and self.email_enabled_var.get():
            owner_email = self.config.get_target_email(target)
            if owner_email:
                try:
                    success = self.notification_manager.notify(result, owner_email)
                    if success:
                        self.root.after(0, lambda: self._add_log_message(f"📧 Immediate email sent to {owner_email} for {target}", "INFO"))
                    else:
                        self.root.after(0, lambda: self._add_log_message(f"⚠️ Immediate email failed for {target} (cooldown/error)", "WARNING"))
                except Exception as e:
                    self.root.after(0, lambda: self._add_log_message(f"❌ Immediate email error for {target}: {str(e)}", "WARNING"))
    
    def _remove_target(self):
        """Hapus target IP terpilih"""
        selected = self.target_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Pilih target yang akan dihapus")
            return
        
        for item in selected:
            target = self.target_tree.item(item)["values"][0]
            self.config.remove_target(target)
            self.host_status.pop(target, None)
            self._add_log_message(f"Removed target: {target}", "INFO")
        
        self.config.save()
        self._update_target_list()
    
    def _update_target_list(self):
        """Update daftar target di treeview dengan info lengkap"""
        # Clear existing items
        for item in self.target_tree.get_children():
            self.target_tree.delete(item)
        
        # Add targets with full info
        for target_info in self.config.get_targets_with_info():
            ip = target_info.get("ip", "")
            name = target_info.get("name", "")
            email = target_info.get("email", "")
            # Columns: IP Address, Name, Owner Email, Status, Latency, Packet Loss, Last Check
            self.target_tree.insert("", tk.END, values=(ip, name, email, "Pending", "N/A", "N/A", "Not checked"))
    
    def _save_settings(self):
        """Simpan settings"""
        try:
            # Update config
            self.config.set("interval", int(self.interval_var.get()))
            self.config.set("latency_threshold", int(self.latency_var.get()))
            self.config.set("packet_loss_threshold", int(self.packetloss_var.get()))
            
            # Update email config
            self.config.set_email_config(
                smtp_server=self.smtp_server_var.get(),
                smtp_port=int(self.smtp_port_var.get()),
                sender_email=self.sender_email_var.get(),
                sender_password=self.sender_password_var.get(),
                recipient_email=self.recipient_email_var.get(),
                enabled=self.email_enabled_var.get()
            )
            
            # Configure email notifier
            if self.email_enabled_var.get():
                self.email_notifier.configure(
                    self.smtp_server_var.get(),
                    int(self.smtp_port_var.get()),
                    self.sender_email_var.get(),
                    self.sender_password_var.get(),
                    self.recipient_email_var.get()
                )
            
            self.config.save()
            messagebox.showinfo("Success", "Settings saved successfully!")
            self._add_log_message("Settings saved", "INFO")
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid value: {e}")
    
    def _test_email(self):
        """Test koneksi email dengan data real-time"""
        # Configure notifier with current values
        self.email_notifier.configure(
            self.smtp_server_var.get(),
            int(self.smtp_port_var.get()),
            self.sender_email_var.get(),
            self.sender_password_var.get(),
            self.recipient_email_var.get()
        )
        
        if self.email_notifier.test_connection():
            # Lakukan ping real-time ke 8.8.8.8 (Google DNS)
            test_target = "8.8.8.8"
            self._add_log_message(f"Testing ping to {test_target}...", "INFO")
            
            # Dapatkan data real-time
            result = self.monitor.check_connection_status(test_target, 200, 20)
            
            # Format data
            min_lat = result.get('min_latency')
            max_lat = result.get('max_latency')
            avg_lat = result.get('avg_latency')
            pkt_loss = result.get('packet_loss')
            status = result.get('status', 'UNKNOWN')
            
            min_lat_str = f"{min_lat:.1f}" if min_lat is not None else "N/A"
            max_lat_str = f"{max_lat:.1f}" if max_lat is not None else "N/A"
            avg_lat_str = f"{avg_lat:.1f}" if avg_lat is not None else "N/A"
            pkt_loss_str = f"{pkt_loss:.1f}" if pkt_loss is not None else "N/A"
            
            # Tentukan pesan berdasarkan status
            if status == "ONLINE":
                status_msg = "✅ Koneksi jaringan BAIK!"
                alert_type = "success"
                subject = "🟢 PyNet Watchdog - Test Email (Jaringan OK)"
            else:
                status_msg = "⚠️ Ada masalah dengan jaringan!"
                alert_type = "warning"
                subject = "🟡 PyNet Watchdog - Test Email (Ada Masalah)"
            
            # Buat body dengan data real-time
            test_body = f"""
Hasil Test Real-Time:
════════════════════════════════
Host/IP      : {test_target} (Google DNS)
Status       : {status}
Jenis        : TEST_EMAIL
Pesan        : Email test dengan data real-time
Waktu        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Statistik (Real-Time):
────────────────────────────────
• Latency Min  : {min_lat_str} ms
• Latency Max  : {max_lat_str} ms
• Latency Avg  : {avg_lat_str} ms
• Packet Loss  : {pkt_loss_str}%

{status_msg}
Konfigurasi email sudah benar!
"""
            success = self.email_notifier._send_notification_with_type(
                subject,
                test_body,
                alert_type
            )
            if success:
                messagebox.showinfo("Success", f"Test email berhasil dikirim!\n\nHasil ping ke {test_target}:\n- Status: {status}\n- Latency: {avg_lat_str} ms\n- Packet Loss: {pkt_loss_str}%")
            else:
                messagebox.showerror("Error", "Gagal mengirim test email")
        else:
            messagebox.showerror("Error", "Koneksi ke server email gagal. Periksa konfigurasi SMTP.")
    
    def _add_log_message(self, message: str, level: str = "INFO"):
        """Tambah pesan ke log display"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] [{level}] {message}\n"
        
        self.log_text.insert(tk.END, log_line, level)
        self.log_text.see(tk.END)
    
    def _clear_log_display(self):
        """Hapus tampilan log"""
        self.log_text.delete(1.0, tk.END)
    
    def _export_log(self):
        """Export log ke JSON"""
        self.logger.export_to_json()
        messagebox.showinfo("Success", "Log exported to network_log.json")
    
    def _check_internet_status(self):
        """Cek status internet"""
        def check():
            connected = ConnectionChecker.check_internet()
            status_text = "● Connected" if connected else "● Disconnected"
            style = "Online.TLabel" if connected else "Offline.TLabel"
            
            self.root.after(0, lambda: self.internet_status_label.configure(text=status_text, style=style))
            
            # Schedule next check
            if hasattr(self, 'root') and self.root.winfo_exists():
                self.root.after(30000, self._check_internet_status)
        
        threading.Thread(target=check, daemon=True).start()
    
    def _on_target_double_click(self, event):
        """Handle double-click pada target untuk membuka form manual email"""
        selected = self.target_tree.selection()
        if not selected:
            return
        
        item = selected[0]
        values = self.target_tree.item(item)["values"]
        
        if len(values) >= 7:
            ip = values[0]
            name = values[1]
            email = values[2]
            status = values[3]
            latency = values[4]
            packet_loss = values[5]
            
            # Fill manual email form
            self.manual_ip_var.set(ip)
            self.manual_name_var.set(name if name else "")
            self.manual_email_var.set(email if email else "")
            self.manual_status_var.set(f"{status} - Latency: {latency}, Packet Loss: {packet_loss}")
            
            # Update status color
            if status == "ONLINE":
                self.manual_status_label.configure(foreground=self.colors["online"])
            elif status == "OFFLINE":
                self.manual_status_label.configure(foreground=self.colors["offline"])
            else:
                self.manual_status_label.configure(foreground=self.colors["warning"])
            
            # Switch to Settings tab
            self.notebook.select(1)  # Index 1 = Settings tab
            
            self._add_log_message(f"Selected {ip} for manual email", "INFO")
    
    def _send_manual_email(self):
        """Kirim email manual ke target yang dipilih"""
        ip = self.manual_ip_var.get()
        email = self.manual_email_var.get()
        name = self.manual_name_var.get()
        status_info = self.manual_status_var.get()
        additional_message = self.manual_message_text.get("1.0", tk.END).strip()
        
        if not ip:
            messagebox.showwarning("Warning", "Pilih target terlebih dahulu dengan double-click di Dashboard")
            return
        
        if not email or "@" not in email:
            messagebox.showwarning("Warning", "Email penerima tidak valid")
            return
        
        # Get sender credentials from settings
        smtp_server = self.smtp_server_var.get()
        smtp_port = int(self.smtp_port_var.get())
        sender_email = self.sender_email_var.get()
        sender_password = self.sender_password_var.get()
        
        if not sender_email or not sender_password:
            messagebox.showerror("Error", "Konfigurasi email pengirim belum lengkap. Isi Sender Email dan App Password.")
            return
        
        # Get current status from host_status
        host_data = self.host_status.get(ip, {})
        current_status = host_data.get("status", "UNKNOWN")
        latency = host_data.get("avg_latency")
        packet_loss = host_data.get("packet_loss")
        
        # Build subject
        name_str = f" ({name})" if name else ""
        subject = f"📧 Pemberitahuan Jaringan: {ip}{name_str}"
        
        # Build body
        latency_str = f"{latency:.1f}" if latency else "N/A"
        pkt_loss_str = f"{packet_loss:.1f}" if packet_loss else "N/A"
        
        body = f"""
Pemberitahuan Manual dari Admin PyNet Watchdog:
════════════════════════════════════════════════
Host/IP      : {ip}
Nama         : {name if name else '-'}
Status       : {current_status}
Waktu        : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Statistik Jaringan:
────────────────────────────────────────────────
• Latency Avg  : {latency_str} ms
• Packet Loss  : {pkt_loss_str}%

Pesan dari Admin:
────────────────────────────────────────────────
{additional_message}
"""
        
        try:
            import smtplib
            import ssl
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = sender_email
            message["To"] = email
            
            # Create HTML body
            html_body = self.email_notifier._create_html_body(subject, body, "info")
            
            part1 = MIMEText(body, "plain")
            part2 = MIMEText(html_body, "html")
            
            message.attach(part1)
            message.attach(part2)
            
            # Send email
            context = ssl.create_default_context()
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, email, message.as_string())
            
            messagebox.showinfo("Success", f"Email berhasil dikirim ke {email}")
            self._add_log_message(f"📧 Manual email sent to {email} for {ip}", "INFO")
            
        except smtplib.SMTPAuthenticationError:
            messagebox.showerror("Error", "Gagal autentikasi email. Periksa Sender Email dan App Password.")
            self._add_log_message(f"❌ Authentication error for manual email", "WARNING")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal mengirim email: {str(e)}")
            self._add_log_message(f"❌ Email error: {str(e)}", "WARNING")
    
    def _clear_manual_email_form(self):
        """Clear form manual email"""
        self.manual_ip_var.set("")
        self.manual_name_var.set("")
        self.manual_email_var.set("")
        self.manual_status_var.set("")
        self.manual_message_text.delete("1.0", tk.END)
        self.manual_message_text.insert("1.0", "Mohon segera periksa kondisi jaringan Anda.")
    
    def _on_closing(self):
        """Handle window close"""
        if self.is_monitoring:
            if messagebox.askokcancel("Quit", "Monitoring sedang berjalan. Yakin ingin keluar?"):
                self.is_monitoring = False
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Entry point aplikasi"""
    root = tk.Tk()
    
    # Set icon if available
    try:
        root.iconbitmap("icon.ico")
    except:
        pass
    
    app = PyNetWatchdog(root)
    root.mainloop()


if __name__ == "__main__":
    main()
