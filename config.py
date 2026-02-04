"""
PyNet Watchdog - Configuration Module
Modul untuk mengelola konfigurasi aplikasi
"""

import json
import os
from typing import List, Dict, Optional

class Config:
    """Kelas untuk mengelola konfigurasi aplikasi"""
    
    DEFAULT_CONFIG = {
        "targets": [
            {"ip": "8.8.8.8", "email": "", "name": "Google DNS"},
            {"ip": "1.1.1.1", "email": "", "name": "Cloudflare DNS"}
        ],  # Default target dengan format baru
        "interval": 5,  # Interval pengecekan dalam detik
        "latency_threshold": 200,  # Batas latency maksimum (ms)
        "packet_loss_threshold": 20,  # Batas packet loss maksimum (%)
        "email": {
            "enabled": False,
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "sender_email": "",
            "sender_password": "",  # App Password untuk Gmail
            "recipient_email": ""
        },
        "log_file": "network_log.txt",
        "auto_start": False
    }
    
    def __init__(self, config_file="config.json"):
        """
        Inisialisasi konfigurasi
        
        Args:
            config_file: Nama file konfigurasi JSON
        """
        self.config_file = config_file
        self.config = self.load()
        
        # Migrasi format lama ke format baru jika diperlukan
        self._migrate_targets()
    
    def _migrate_targets(self):
        """
        Migrasi format targets lama (list string) ke format baru (list dict)
        """
        targets = self.config.get("targets", [])
        if targets and isinstance(targets[0], str):
            # Format lama: ["8.8.8.8", "1.1.1.1"]
            # Konversi ke format baru: [{"ip": "8.8.8.8", "email": "", "name": ""}, ...]
            new_targets = []
            for ip in targets:
                new_targets.append({
                    "ip": ip,
                    "email": "",
                    "name": ""
                })
            self.config["targets"] = new_targets
            self.save()
            print("Config migrated to new format with email support")
    
    def load(self):
        """
        Load konfigurasi dari file JSON
        
        Returns:
            dict: Konfigurasi yang dimuat atau default jika file tidak ada
        """
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    # Merge dengan default config untuk memastikan semua key ada
                    merged = self.DEFAULT_CONFIG.copy()
                    self._deep_merge(merged, loaded_config)
                    return merged
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading config: {e}")
                return self.DEFAULT_CONFIG.copy()
        return self.DEFAULT_CONFIG.copy()
    
    def _deep_merge(self, base, update):
        """
        Deep merge dua dictionary
        
        Args:
            base: Dictionary dasar
            update: Dictionary update
        """
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def save(self):
        """Simpan konfigurasi ke file JSON"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"Error saving config: {e}")
            return False
    
    def get(self, key, default=None):
        """
        Ambil nilai konfigurasi
        
        Args:
            key: Key konfigurasi
            default: Nilai default jika key tidak ditemukan
            
        Returns:
            Nilai konfigurasi
        """
        return self.config.get(key, default)
    
    def set(self, key, value):
        """
        Set nilai konfigurasi
        
        Args:
            key: Key konfigurasi
            value: Nilai baru
        """
        self.config[key] = value
    
    def get_email_config(self):
        """
        Ambil konfigurasi email
        
        Returns:
            dict: Konfigurasi email
        """
        return self.config.get("email", {})
    
    def set_email_config(self, smtp_server, smtp_port, sender_email, 
                         sender_password, recipient_email, enabled=True):
        """
        Set konfigurasi email
        
        Args:
            smtp_server: Server SMTP
            smtp_port: Port SMTP
            sender_email: Email pengirim
            sender_password: Password email (App Password untuk Gmail)
            recipient_email: Email penerima
            enabled: Status aktif notifikasi email
        """
        self.config["email"] = {
            "enabled": enabled,
            "smtp_server": smtp_server,
            "smtp_port": smtp_port,
            "sender_email": sender_email,
            "sender_password": sender_password,
            "recipient_email": recipient_email
        }
    
    def add_target(self, ip_address: str, owner_email: str = "", name: str = ""):
        """
        Tambah target IP untuk dipantau
        
        Args:
            ip_address: Alamat IP target
            owner_email: Email pemilik IP (opsional)
            name: Nama/deskripsi target (opsional)
        """
        # Cek apakah IP sudah ada
        for target in self.config["targets"]:
            if isinstance(target, dict) and target.get("ip") == ip_address:
                return  # IP sudah ada
            elif isinstance(target, str) and target == ip_address:
                return  # IP sudah ada (format lama)
        
        self.config["targets"].append({
            "ip": ip_address,
            "email": owner_email,
            "name": name
        })
    
    def remove_target(self, ip_address: str):
        """
        Hapus target IP dari daftar pantauan
        
        Args:
            ip_address: Alamat IP target
        """
        self.config["targets"] = [
            t for t in self.config["targets"]
            if not (isinstance(t, dict) and t.get("ip") == ip_address)
            and not (isinstance(t, str) and t == ip_address)
        ]
    
    def get_targets(self) -> List[str]:
        """
        Ambil daftar IP target
        
        Returns:
            list: Daftar alamat IP target (hanya IP saja)
        """
        targets = self.config.get("targets", [])
        result = []
        for target in targets:
            if isinstance(target, dict):
                result.append(target.get("ip", ""))
            else:
                result.append(str(target))
        return result
    
    def get_targets_with_info(self) -> List[Dict]:
        """
        Ambil daftar target dengan info lengkap (IP, email, name)
        
        Returns:
            list: Daftar dict {ip, email, name}
        """
        targets = self.config.get("targets", [])
        result = []
        for target in targets:
            if isinstance(target, dict):
                result.append({
                    "ip": target.get("ip", ""),
                    "email": target.get("email", ""),
                    "name": target.get("name", "")
                })
            else:
                result.append({
                    "ip": str(target),
                    "email": "",
                    "name": ""
                })
        return result
    
    def get_target_email(self, ip_address: str) -> str:
        """
        Ambil email pemilik berdasarkan IP
        
        Args:
            ip_address: Alamat IP target
            
        Returns:
            str: Email pemilik atau string kosong jika tidak ada
        """
        for target in self.config.get("targets", []):
            if isinstance(target, dict) and target.get("ip") == ip_address:
                return target.get("email", "")
        return ""
    
    def get_target_info(self, ip_address: str) -> Optional[Dict]:
        """
        Ambil info lengkap target berdasarkan IP
        
        Args:
            ip_address: Alamat IP target
            
        Returns:
            dict: Info target {ip, email, name} atau None jika tidak ada
        """
        for target in self.config.get("targets", []):
            if isinstance(target, dict) and target.get("ip") == ip_address:
                return target
        return None
    
    def update_target(self, ip_address: str, email: str = None, name: str = None):
        """
        Update info target
        
        Args:
            ip_address: Alamat IP target
            email: Email baru (opsional)
            name: Nama baru (opsional)
        """
        for target in self.config["targets"]:
            if isinstance(target, dict) and target.get("ip") == ip_address:
                if email is not None:
                    target["email"] = email
                if name is not None:
                    target["name"] = name
                break


if __name__ == "__main__":
    # Test konfigurasi
    config = Config()
    print("Current config:", config.config)
    print("Targets:", config.get_targets())
    print("Targets with info:", config.get_targets_with_info())
    config.save()
    print("Config saved to config.json")
