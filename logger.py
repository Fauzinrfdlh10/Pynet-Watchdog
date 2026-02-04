"""
PyNet Watchdog - Logger Module
Modul untuk mencatat aktivitas jaringan ke file log
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import json


class NetworkLogger:
    """Kelas untuk logging aktivitas jaringan"""
    
    def __init__(self, log_file: str = "network_log.txt", max_entries: int = 10000):
        """
        Inisialisasi Network Logger
        
        Args:
            log_file: Nama file log
            max_entries: Maksimum jumlah entri dalam memori
        """
        self.log_file = log_file
        self.max_entries = max_entries
        self.log_entries: List[Dict] = []
        self._ensure_log_file()
    
    def _ensure_log_file(self):
        """Pastikan file log ada"""
        if not os.path.exists(self.log_file):
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write(f"# PyNet Watchdog Network Log\n")
                f.write(f"# Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 80 + "\n\n")
    
    def log(self, host: str, status: str, latency: Optional[float] = None,
            packet_loss: Optional[float] = None, issue_type: Optional[str] = None,
            issue_message: Optional[str] = None):
        """
        Tambah entri log baru
        
        Args:
            host: Alamat IP atau hostname
            status: Status koneksi (ONLINE, OFFLINE, WARNING)
            latency: Latency dalam ms
            packet_loss: Packet loss dalam %
            issue_type: Jenis gangguan
            issue_message: Pesan gangguan
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        entry = {
            "timestamp": timestamp,
            "host": host,
            "status": status,
            "latency": latency,
            "packet_loss": packet_loss,
            "issue_type": issue_type,
            "issue_message": issue_message
        }
        
        # Tambah ke memori
        self.log_entries.append(entry)
        
        # Batasi jumlah entri di memori
        if len(self.log_entries) > self.max_entries:
            self.log_entries = self.log_entries[-self.max_entries:]
        
        # Tulis ke file
        self._write_entry(entry)
    
    def _write_entry(self, entry: Dict):
        """
        Tulis satu entri ke file log
        
        Args:
            entry: Data entri log
        """
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                status_icon = self._get_status_icon(entry["status"])
                
                log_line = f"[{entry['timestamp']}] {status_icon} {entry['host']}"
                
                if entry["status"] == "ONLINE":
                    if entry["latency"]:
                        log_line += f" | Latency: {entry['latency']:.1f}ms"
                    if entry["packet_loss"] is not None:
                        log_line += f" | Packet Loss: {entry['packet_loss']:.1f}%"
                elif entry["issue_message"]:
                    log_line += f" | {entry['issue_message']}"
                
                f.write(log_line + "\n")
        except IOError as e:
            print(f"Error writing to log file: {e}")
    
    def _get_status_icon(self, status: str) -> str:
        """
        Dapatkan ikon status
        
        Args:
            status: Status koneksi
            
        Returns:
            str: Ikon status
        """
        icons = {
            "ONLINE": "[✓]",
            "OFFLINE": "[✗]",
            "WARNING": "[!]"
        }
        return icons.get(status, "[?]")
    
    def log_from_result(self, result: Dict):
        """
        Log dari hasil network monitor
        
        Args:
            result: Hasil dari NetworkMonitor.check_connection_status()
        """
        self.log(
            host=result.get("host", "Unknown"),
            status=result.get("status", "Unknown"),
            latency=result.get("avg_latency"),
            packet_loss=result.get("packet_loss"),
            issue_type=result.get("issue_type"),
            issue_message=result.get("issue_message")
        )
    
    def get_recent_entries(self, count: int = 100) -> List[Dict]:
        """
        Ambil entri log terbaru
        
        Args:
            count: Jumlah entri yang diambil
            
        Returns:
            List[Dict]: Daftar entri log
        """
        return self.log_entries[-count:]
    
    def get_entries_by_host(self, host: str, count: int = 50) -> List[Dict]:
        """
        Ambil entri log untuk host tertentu
        
        Args:
            host: Alamat IP atau hostname
            count: Jumlah entri maksimum
            
        Returns:
            List[Dict]: Daftar entri log untuk host tersebut
        """
        host_entries = [e for e in self.log_entries if e["host"] == host]
        return host_entries[-count:]
    
    def get_issues_only(self, count: int = 50) -> List[Dict]:
        """
        Ambil entri log yang berisi gangguan saja
        
        Args:
            count: Jumlah entri maksimum
            
        Returns:
            List[Dict]: Daftar entri log dengan gangguan
        """
        issue_entries = [e for e in self.log_entries if e["status"] != "ONLINE"]
        return issue_entries[-count:]
    
    def export_to_json(self, filename: str = "network_log.json"):
        """
        Export log ke file JSON
        
        Args:
            filename: Nama file output
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.log_entries, f, indent=2, ensure_ascii=False)
            print(f"Log exported to {filename}")
        except IOError as e:
            print(f"Error exporting log: {e}")
    
    def clear_log(self, keep_file: bool = True):
        """
        Hapus semua entri log
        
        Args:
            keep_file: Jika True, file log tetap ada tapi kosong
        """
        self.log_entries.clear()
        
        if keep_file:
            self._ensure_log_file()
        elif os.path.exists(self.log_file):
            os.remove(self.log_file)
    
    def get_statistics(self) -> Dict:
        """
        Dapatkan statistik dari log
        
        Returns:
            Dict: Statistik log
        """
        if not self.log_entries:
            return {
                "total_entries": 0,
                "online_count": 0,
                "offline_count": 0,
                "warning_count": 0,
                "uptime_percentage": 0
            }
        
        online = sum(1 for e in self.log_entries if e["status"] == "ONLINE")
        offline = sum(1 for e in self.log_entries if e["status"] == "OFFLINE")
        warning = sum(1 for e in self.log_entries if e["status"] == "WARNING")
        total = len(self.log_entries)
        
        return {
            "total_entries": total,
            "online_count": online,
            "offline_count": offline,
            "warning_count": warning,
            "uptime_percentage": (online / total * 100) if total > 0 else 0
        }


if __name__ == "__main__":
    # Test logger
    logger = NetworkLogger()
    
    print("Testing Network Logger")
    print("=" * 50)
    
    # Test logging berbagai status
    logger.log("8.8.8.8", "ONLINE", latency=25.5, packet_loss=0.0)
    logger.log("192.168.1.1", "OFFLINE", issue_type="CONNECTION_LOST", 
               issue_message="Host tidak dapat dijangkau")
    logger.log("1.1.1.1", "WARNING", latency=250.0, packet_loss=10.0,
               issue_type="HIGH_LATENCY", issue_message="Latency tinggi: 250ms")
    
    # Tampilkan entri terbaru
    print("\nRecent entries:")
    for entry in logger.get_recent_entries():
        print(f"  {entry}")
    
    # Tampilkan statistik
    print("\nStatistics:")
    stats = logger.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print(f"\nLog file: {logger.log_file}")
