"""
PyNet Watchdog - Network Monitor Module
Modul untuk monitoring status jaringan, latency, dan packet loss
"""

import socket
import time
import statistics
from typing import Tuple, Optional, Dict, List

try:
    from ping3 import ping
    PING3_AVAILABLE = True
except ImportError:
    PING3_AVAILABLE = False
    print("Warning: ping3 not installed. Using socket-based connectivity check.")


class NetworkMonitor:
    """Kelas untuk monitoring jaringan"""
    
    def __init__(self, timeout: float = 2.0, ping_count: int = 4):
        """
        Inisialisasi Network Monitor
        
        Args:
            timeout: Timeout untuk setiap ping dalam detik
            ping_count: Jumlah ping untuk menghitung statistik
        """
        self.timeout = timeout
        self.ping_count = ping_count
    
    def ping_host(self, host: str) -> Tuple[bool, Optional[float]]:
        """
        Ping satu host dan kembalikan status serta latency
        
        Args:
            host: Alamat IP atau hostname
            
        Returns:
            Tuple[bool, Optional[float]]: (is_reachable, latency_ms)
        """
        if PING3_AVAILABLE:
            try:
                latency = ping(host, timeout=self.timeout)
                if latency is not None and latency is not False:
                    return True, latency * 1000  # Convert to ms
                return False, None
            except Exception as e:
                print(f"Ping error for {host}: {e}")
                return False, None
        else:
            # Fallback: gunakan socket connection check
            return self._socket_check(host)
    
    def _socket_check(self, host: str, port: int = 80) -> Tuple[bool, Optional[float]]:
        """
        Check koneksi menggunakan socket sebagai fallback
        
        Args:
            host: Alamat IP atau hostname
            port: Port untuk koneksi (default: 80)
            
        Returns:
            Tuple[bool, Optional[float]]: (is_reachable, latency_ms)
        """
        try:
            start_time = time.time()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((host, port))
            latency = (time.time() - start_time) * 1000
            sock.close()
            
            if result == 0:
                return True, latency
            return False, None
        except socket.error:
            return False, None
    
    def measure_latency(self, host: str) -> Dict:
        """
        Ukur latency dengan multiple ping dan hitung statistik
        
        Args:
            host: Alamat IP atau hostname
            
        Returns:
            Dict dengan statistik latency
        """
        latencies = []
        successful_pings = 0
        
        for _ in range(self.ping_count):
            is_reachable, latency = self.ping_host(host)
            if is_reachable and latency is not None:
                latencies.append(latency)
                successful_pings += 1
            time.sleep(0.2)  # Delay antar ping
        
        if latencies:
            return {
                "host": host,
                "is_reachable": True,
                "min_latency": min(latencies),
                "max_latency": max(latencies),
                "avg_latency": statistics.mean(latencies),
                "packet_loss": ((self.ping_count - successful_pings) / self.ping_count) * 100,
                "successful_pings": successful_pings,
                "total_pings": self.ping_count
            }
        else:
            return {
                "host": host,
                "is_reachable": False,
                "min_latency": None,
                "max_latency": None,
                "avg_latency": None,
                "packet_loss": 100.0,
                "successful_pings": 0,
                "total_pings": self.ping_count
            }
    
    def check_connection_status(self, host: str, latency_threshold: float = 200,
                                 packet_loss_threshold: float = 20) -> Dict:
        """
        Cek status koneksi dan deteksi gangguan
        
        Args:
            host: Alamat IP atau hostname
            latency_threshold: Batas latency maksimum (ms)
            packet_loss_threshold: Batas packet loss maksimum (%)
            
        Returns:
            Dict dengan status koneksi dan detail gangguan
        """
        result = self.measure_latency(host)
        
        # Tentukan status
        if not result["is_reachable"]:
            status = "OFFLINE"
            issue_type = "CONNECTION_LOST"
            issue_message = f"Host {host} tidak dapat dijangkau"
        elif result["packet_loss"] >= packet_loss_threshold:
            status = "WARNING"
            issue_type = "HIGH_PACKET_LOSS"
            issue_message = f"Packet loss tinggi: {result['packet_loss']:.1f}%"
        elif result["avg_latency"] and result["avg_latency"] >= latency_threshold:
            status = "WARNING"
            issue_type = "HIGH_LATENCY"
            issue_message = f"Latency tinggi: {result['avg_latency']:.1f}ms"
        else:
            status = "ONLINE"
            issue_type = None
            issue_message = None
        
        result["status"] = status
        result["issue_type"] = issue_type
        result["issue_message"] = issue_message
        result["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        
        return result
    
    def monitor_multiple_hosts(self, hosts: List[str], 
                               latency_threshold: float = 200,
                               packet_loss_threshold: float = 20) -> List[Dict]:
        """
        Monitor multiple hosts
        
        Args:
            hosts: Daftar alamat IP atau hostname
            latency_threshold: Batas latency maksimum (ms)
            packet_loss_threshold: Batas packet loss maksimum (%)
            
        Returns:
            List[Dict]: Hasil monitoring untuk setiap host
        """
        results = []
        for host in hosts:
            result = self.check_connection_status(host, latency_threshold, packet_loss_threshold)
            results.append(result)
        return results


class ConnectionChecker:
    """Kelas untuk pengecekan koneksi sederhana"""
    
    @staticmethod
    def check_internet(test_host: str = "8.8.8.8", port: int = 53, timeout: float = 3) -> bool:
        """
        Cek apakah ada koneksi internet
        
        Args:
            test_host: Host untuk test (default: Google DNS)
            port: Port untuk test
            timeout: Timeout dalam detik
            
        Returns:
            bool: True jika ada koneksi internet
        """
        try:
            socket.setdefaulttimeout(timeout)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((test_host, port))
            return True
        except socket.error:
            return False
    
    @staticmethod
    def resolve_hostname(hostname: str) -> Optional[str]:
        """
        Resolve hostname ke IP address
        
        Args:
            hostname: Nama host
            
        Returns:
            Optional[str]: IP address atau None jika gagal
        """
        try:
            return socket.gethostbyname(hostname)
        except socket.gaierror:
            return None
    
    @staticmethod
    def get_local_ip() -> str:
        """
        Dapatkan IP address lokal
        
        Returns:
            str: IP address lokal
        """
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"


if __name__ == "__main__":
    # Test network monitor
    monitor = NetworkMonitor()
    
    print("Testing network monitoring...")
    print("-" * 50)
    
    # Test single ping
    is_reachable, latency = monitor.ping_host("8.8.8.8")
    print(f"Ping 8.8.8.8: Reachable={is_reachable}, Latency={latency:.2f}ms" if latency else f"Ping 8.8.8.8: Unreachable")
    
    # Test full status check
    print("\nFull status check:")
    result = monitor.check_connection_status("8.8.8.8")
    for key, value in result.items():
        print(f"  {key}: {value}")
    
    # Test internet connectivity
    print(f"\nInternet connected: {ConnectionChecker.check_internet()}")
    print(f"Local IP: {ConnectionChecker.get_local_ip()}")
