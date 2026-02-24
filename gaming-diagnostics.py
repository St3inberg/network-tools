#!/usr/bin/env python3
"""
Gaming Packet Loss Diagnostics Tool
Specialized tool for diagnosing packet loss issues in online games like PUBG
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import subprocess
import re
import platform
import socket
from typing import Dict, List
from datetime import datetime
import time


class GamingDiagnosticsTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Gaming Packet Loss Diagnostics")
        self.root.geometry("1000x800")
        self.root.resizable(True, True)
        
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.os_type = platform.system()
        self.is_checking = False
        self.is_monitoring = False
        
        # Common gaming server IPs (example PUBG regions)
        self.gaming_servers = {
            "PUBG NA East": "52.86.190.0/24",
            "PUBG NA West": "52.33.184.0/24",
            "PUBG EU": "52.29.0.0/24",
            "PUBG Asia": "54.251.140.0/24",
        }
        
        # Representative IPs for testing
        self.test_servers = {
            "PUBG NA East": ["52.86.190.1", "52.86.190.10"],
            "PUBG NA West": ["52.33.184.1", "52.33.184.10"],
            "PUBG EU": ["52.29.0.1", "52.29.0.10"],
            "PUBG Asia": ["54.251.140.1", "54.251.140.10"],
            "CDN Google": "8.8.8.8",
            "CDN Cloudflare": "1.1.1.1",
            "CDN AWS": "52.84.0.1",
        }
        
        self.setup_ui()
        self.load_server_config()
    
    def setup_ui(self):
        """Setup the GUI components"""
        
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="🎮 Gaming Packet Loss Diagnostics", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 15))
        
        # Game selection
        game_frame = ttk.LabelFrame(main_frame, text="Game & Settings", padding="10")
        game_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        game_frame.columnconfigure(1, weight=1)
        
        ttk.Label(game_frame, text="Game:").grid(row=0, column=0, sticky=tk.W)
        self.game_var = tk.StringVar(value="PUBG")
        game_combo = ttk.Combobox(game_frame, textvariable=self.game_var, 
                                  values=["PUBG", "Valorant", "CS:GO", "Fortnite", "Custom"], 
                                  state="readonly", width=20)
        game_combo.grid(row=0, column=1, sticky=tk.W, padx=(5, 5))
        
        ttk.Label(game_frame, text="Custom Servers (comma-separated):").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.custom_servers_entry = ttk.Entry(game_frame, font=("Arial", 10))
        self.custom_servers_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(5, 5), pady=(5, 0))
        
        ttk.Label(game_frame, text="Test Duration (seconds):").grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.duration_var = tk.IntVar(value=30)
        duration_spinbox = ttk.Spinbox(game_frame, from_=10, to=300, textvariable=self.duration_var, width=10)
        duration_spinbox.grid(row=2, column=1, sticky=tk.W, padx=(5, 5), pady=(5, 0))
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.diagnose_btn = ttk.Button(button_frame, text="Run Diagnostics", command=self.start_diagnostics)
        self.diagnose_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.monitor_btn = ttk.Button(button_frame, text="Start Monitoring", command=self.start_monitoring)
        self.monitor_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_btn = ttk.Button(button_frame, text="Stop", command=self.stop_check, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.clear_btn = ttk.Button(button_frame, text="Clear Results", command=self.clear_results)
        self.clear_btn.pack(side=tk.LEFT)
        
        # Progress and status
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.status_label = ttk.Label(main_frame, text="Ready", font=("Arial", 9))
        self.status_label.grid(row=4, column=0, columnspan=4, sticky=tk.W, pady=(0, 10))
        
        # Results section
        results_frame = ttk.LabelFrame(main_frame, text="Server Results", padding="10")
        results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        tree_scroll_y = ttk.Scrollbar(results_frame)
        tree_scroll_y.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        tree_scroll_x = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.grid(row=1, column=0, sticky=(tk.E, tk.W))
        
        self.tree = ttk.Treeview(
            results_frame,
            columns=('Server', 'Region', 'Status', 'Loss %', 'Ping (ms)', 'Jitter (ms)', 'Issue'),
            height=15,
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set
        )
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        self.tree.heading('#0', text='#')
        self.tree.column('#0', width=30)
        
        columns = {
            'Server': 180,
            'Region': 140,
            'Status': 80,
            'Loss %': 80,
            'Ping (ms)': 90,
            'Jitter (ms)': 90,
            'Issue': 200
        }
        
        for col, width in columns.items():
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width)
        
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Diagnostics section
        diag_frame = ttk.LabelFrame(main_frame, text="Diagnostics & Recommendations", padding="10")
        diag_frame.grid(row=6, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        diag_frame.columnconfigure(0, weight=1)
        
        self.diag_text = tk.Text(diag_frame, height=8, wrap=tk.WORD, font=("Courier", 9))
        self.diag_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        diag_scroll = ttk.Scrollbar(diag_frame, orient=tk.VERTICAL, command=self.diag_text.yview)
        diag_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.diag_text.config(yscrollcommand=diag_scroll.set)
        
        diag_frame.rowconfigure(0, weight=1)
    
    def load_server_config(self):
        """Load server configuration based on game selection"""
        game = self.game_var.get()
        # Can be expanded with more games
        pass
    
    def start_diagnostics(self):
        """Start diagnostics"""
        self.is_checking = True
        self.is_monitoring = False
        self.diagnose_btn.config(state=tk.DISABLED)
        self.monitor_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.clear_results()
        self.progress.start()
        
        thread = threading.Thread(target=self.run_diagnostics, daemon=True)
        thread.start()
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.is_monitoring = True
        self.is_checking = True
        self.monitor_btn.config(state=tk.DISABLED)
        self.diagnose_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.clear_results()
        self.progress.start()
        
        thread = threading.Thread(target=self.run_monitoring, daemon=True)
        thread.start()
    
    def stop_check(self):
        """Stop the current operation"""
        self.is_checking = False
        self.is_monitoring = False
        self.progress.stop()
        self.diagnose_btn.config(state=tk.NORMAL)
        self.monitor_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.update_status("Stopped by user")
    
    def run_diagnostics(self):
        """Run full diagnostics"""
        servers_to_check = self.get_servers_to_check()
        duration = self.duration_var.get()
        results = {}
        
        for idx, (name, ip_list) in enumerate(servers_to_check.items()):
            if not self.is_checking:
                break
            
            ips = ip_list if isinstance(ip_list, list) else [ip_list]
            
            for ip in ips:
                if not self.is_checking:
                    break
                
                self.update_status(f"Testing {name} ({ip})...")
                result = self.detailed_ping_test(ip, duration)
                result['name'] = name
                result['ip'] = ip
                results[f"{name}-{ip}"] = result
                self.update_tree_result(len(results), name, ip, result)
        
        self.progress.stop()
        self.diagnose_btn.config(state=tk.NORMAL)
        self.monitor_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.generate_diagnostics_report(results)
        self.update_status("Diagnostics completed")
    
    def run_monitoring(self):
        """Run continuous monitoring"""
        servers_to_check = self.get_servers_to_check()
        duration = self.duration_var.get()
        
        iteration = 0
        while self.is_monitoring:
            iteration += 1
            self.update_status(f"Monitoring (Iteration {iteration})...")
            
            for name, ip_list in servers_to_check.items():
                if not self.is_monitoring:
                    break
                
                ips = ip_list if isinstance(ip_list, list) else [ip_list]
                
                for ip in ips:
                    if not self.is_monitoring:
                        break
                    
                    result = self.detailed_ping_test(ip, 10)
                    result['name'] = name
                    result['ip'] = ip
                    self.update_tree_result(1, name, ip, result)
            
            if self.is_monitoring:
                time.sleep(5)  # Wait before next iteration
        
        self.progress.stop()
        self.diagnose_btn.config(state=tk.NORMAL)
        self.monitor_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
    
    def get_servers_to_check(self):
        """Get list of servers to check"""
        custom = self.custom_servers_entry.get().strip()
        if custom:
            return {ip.strip(): ip.strip() for ip in custom.split(",")}
        
        game = self.game_var.get()
        if game == "PUBG":
            return {
                "PUBG NA East": "52.86.190.10",
                "PUBG NA West": "52.33.184.10",
                "PUBG EU": "52.29.0.10",
                "PUBG Asia": "54.251.140.10",
            }
        elif game == "Valorant":
            return {
                "Valorant NA": "104.16.123.1",
                "Valorant EU": "104.18.5.1",
                "Valorant LATAM": "104.21.11.1",
            }
        else:
            return {"Google DNS": "8.8.8.8", "Cloudflare DNS": "1.1.1.1"}
    
    def detailed_ping_test(self, host: str, duration: int) -> Dict:
        """Perform detailed ping test with jitter calculation"""
        ping_times = []
        
        try:
            if self.os_type == "Windows":
                cmd = ["ping", "-n", "10", host]
            else:
                cmd = ["ping", "-c", "10", host]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            ping_times = self.extract_ping_times(result.stdout)
            
            if not ping_times:
                return {
                    'success': False,
                    'error': 'No response',
                    'packet_loss': 100,
                    'avg_ping': 0,
                    'min_ping': 0,
                    'max_ping': 0,
                    'jitter': 0
                }
            
            packet_loss = ((10 - len(ping_times)) / 10) * 100
            avg_ping = sum(ping_times) / len(ping_times)
            min_ping = min(ping_times)
            max_ping = max(ping_times)
            
            # Calculate jitter (standard deviation)
            variance = sum((x - avg_ping) ** 2 for x in ping_times) / len(ping_times)
            jitter = variance ** 0.5
            
            return {
                'success': True,
                'packet_loss': packet_loss,
                'avg_ping': avg_ping,
                'min_ping': min_ping,
                'max_ping': max_ping,
                'jitter': jitter,
                'error': None
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'packet_loss': 100,
                'avg_ping': 0,
                'min_ping': 0,
                'max_ping': 0,
                'jitter': 0
            }
    
    def extract_ping_times(self, output: str) -> List[float]:
        """Extract ping times from ping output"""
        ping_times = []
        
        if self.os_type == "Windows":
            matches = re.findall(r'time=(\d+)ms', output)
        else:
            matches = re.findall(r'time=([\d.]+)\s*ms', output)
        
        for match in matches:
            try:
                ping_times.append(float(match))
            except ValueError:
                pass
        
        return ping_times
    
    def get_issue_description(self, result: Dict) -> str:
        """Generate issue description based on results"""
        if not result['success']:
            return "Host unreachable"
        
        issues = []
        loss = result['packet_loss']
        jitter = result['jitter']
        ping = result['avg_ping']
        
        if loss > 5:
            issues.append(f"High packet loss ({loss:.1f}%)")
        if jitter > 100:
            issues.append(f"High jitter ({jitter:.1f}ms)")
        if ping > 150:
            issues.append(f"High latency ({ping:.0f}ms)")
        
        return " | ".join(issues) if issues else "OK"
    
    def get_status_visual(self, result: Dict) -> str:
        """Get visual status indicator"""
        if not result['success']:
            return "✗"
        
        loss = result['packet_loss']
        if loss == 0 and result['jitter'] < 50:
            return "✓"
        elif loss < 1:
            return "⚠"
        else:
            return "✗"
    
    def update_tree_result(self, idx, name, ip, result):
        """Update tree with result"""
        status = self.get_status_visual(result)
        issue = self.get_issue_description(result)
        
        loss_text = f"{result['packet_loss']:.1f}%" if result['success'] else "N/A"
        ping_text = f"{result['avg_ping']:.0f}" if result['success'] else "N/A"
        jitter_text = f"{result['jitter']:.1f}" if result['success'] else "N/A"
        
        # Remove old entry if exists
        for item in self.tree.get_children():
            if name in self.tree.item(item)['values']:
                self.tree.delete(item)
                break
        
        self.tree.insert('', 'end', text="*", values=(
            name,
            ip,
            status,
            loss_text,
            ping_text,
            jitter_text,
            issue
        ))
    
    def clear_results(self):
        """Clear all results"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.diag_text.config(state=tk.NORMAL)
        self.diag_text.delete(1.0, tk.END)
        self.diag_text.config(state=tk.DISABLED)
    
    def generate_diagnostics_report(self, results: Dict):
        """Generate diagnostics report"""
        report = "=== GAME NETWORKING DIAGNOSTICS ===\n\n"
        
        successful = [r for r in results.values() if r['success']]
        failed = [r for r in results.values() if not r['success']]
        
        if failed:
            report += f"⚠ {len(failed)} server(s) unreachable\n"
        
        high_loss = [r for r in successful if r['packet_loss'] > 1]
        high_jitter = [r for r in successful if r['jitter'] > 50]
        high_ping = [r for r in successful if r['avg_ping'] > 100]
        
        report += f"\n📊 SUMMARY:\n"
        report += f"  Tested: {len(results)} servers\n"
        report += f"  Reachable: {len(successful)}\n"
        report += f"  High Packet Loss: {len(high_loss)}\n"
        report += f"  High Jitter: {len(high_jitter)}\n"
        report += f"  High Latency: {len(high_ping)}\n"
        
        report += f"\n🔧 RECOMMENDATIONS:\n"
        
        if high_loss:
            report += "  • High packet loss detected - Check your ISP connection\n"
            report += "  • Try wired ethernet instead of WiFi\n"
            report += "  • Reduce other network activity (downloads, streaming)\n"
        
        if high_jitter:
            report += "  • High jitter detected - Your connection is unstable\n"
            report += "  • Restart your router\n"
            report += "  • Check for WiFi interference\n"
        
        if high_ping:
            report += "  • High latency detected - Select closer game server\n"
            report += "  • Check your ISP speed\n"
        
        if not high_loss and not high_jitter and not high_ping:
            report += "  ✓ Your network looks good for gaming!\n"
        
        self.diag_text.config(state=tk.NORMAL)
        self.diag_text.delete(1.0, tk.END)
        self.diag_text.insert(tk.END, report)
        self.diag_text.config(state=tk.DISABLED)
    
    def update_status(self, text):
        """Update status label"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_label.config(text=f"[{timestamp}] {text}")
        self.root.update_idletasks()


def main():
    root = tk.Tk()
    app = GamingDiagnosticsTool(root)
    root.mainloop()


if __name__ == "__main__":
    main()
