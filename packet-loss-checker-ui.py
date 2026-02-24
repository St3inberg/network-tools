#!/usr/bin/env python3
"""
Packet Loss Checker GUI Tool
GUI interface for checking packet loss to specified hosts
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import subprocess
import re
import platform
from typing import Dict
from datetime import datetime


class PacketLossCheckerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Packet Loss Checker")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Set style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.os_type = platform.system()
        self.is_checking = False
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the GUI components"""
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Packet Loss Checker", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 15))
        
        # Input section
        input_frame = ttk.LabelFrame(main_frame, text="Host Configuration", padding="10")
        input_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        input_frame.columnconfigure(1, weight=1)
        
        ttk.Label(input_frame, text="Hosts to Check:").grid(row=0, column=0, sticky=tk.W)
        self.hosts_entry = ttk.Entry(input_frame, font=("Arial", 10))
        self.hosts_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(5, 5))
        self.hosts_entry.insert(0, "8.8.8.8 google.com 1.1.1.1")
        
        ttk.Label(input_frame, text="Packet Count:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.count_var = tk.IntVar(value=4)
        count_spinbox = ttk.Spinbox(input_frame, from_=1, to=100, textvariable=self.count_var, width=10)
        count_spinbox.grid(row=1, column=1, sticky=tk.W, padx=(5, 5), pady=(5, 0))
        
        # Button section
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.check_btn = ttk.Button(button_frame, text="Start Check", command=self.start_check)
        self.check_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_btn = ttk.Button(button_frame, text="Stop", command=self.stop_check, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.clear_btn = ttk.Button(button_frame, text="Clear Results", command=self.clear_results)
        self.clear_btn.pack(side=tk.LEFT)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_label = ttk.Label(main_frame, text="Ready", font=("Arial", 9))
        self.status_label.grid(row=4, column=0, columnspan=4, sticky=tk.W, pady=(0, 10))
        
        # Results section
        results_frame = ttk.LabelFrame(main_frame, text="Results", padding="10")
        results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        # Create Treeview with scrollbars
        tree_scroll_y = ttk.Scrollbar(results_frame)
        tree_scroll_y.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        tree_scroll_x = ttk.Scrollbar(results_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.grid(row=1, column=0, sticky=(tk.E, tk.W))
        
        self.tree = ttk.Treeview(
            results_frame,
            columns=('Host', 'Status', 'Loss %', 'Sent', 'Recv', 'Min (ms)', 'Avg (ms)', 'Max (ms)'),
            height=15,
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set
        )
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        # Configure columns
        self.tree.heading('#0', text='#')
        self.tree.column('#0', width=30)
        
        column_widths = {
            'Host': 150,
            'Status': 100,
            'Loss %': 80,
            'Sent': 70,
            'Recv': 70,
            'Min (ms)': 100,
            'Avg (ms)': 100,
            'Max (ms)': 100
        }
        
        for col, width in column_widths.items():
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width)
        
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Summary section
        summary_frame = ttk.LabelFrame(main_frame, text="Summary", padding="10")
        summary_frame.grid(row=6, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        summary_frame.columnconfigure(0, weight=1)
        
        self.summary_label = ttk.Label(summary_frame, text="No results yet", font=("Arial", 9))
        self.summary_label.grid(row=0, column=0, sticky=tk.W)
    
    def start_check(self):
        """Start packet loss checking in a separate thread"""
        hosts_text = self.hosts_entry.get().strip()
        if not hosts_text:
            messagebox.showerror("Error", "Please enter at least one host")
            return
        
        hosts = [h.strip() for h in hosts_text.split()]
        if not hosts:
            messagebox.showerror("Error", "Please enter valid hosts")
            return
        
        self.is_checking = True
        self.check_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.clear_results()
        self.progress.start()
        
        # Run check in separate thread
        thread = threading.Thread(target=self.perform_checks, args=(hosts,), daemon=True)
        thread.start()
    
    def stop_check(self):
        """Stop the current checking process"""
        self.is_checking = False
        self.progress.stop()
        self.check_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.update_status("Stopped by user")
    
    def perform_checks(self, hosts):
        """Perform packet loss checks for all hosts"""
        results = {}
        count = self.count_var.get()
        
        for idx, host in enumerate(hosts):
            if not self.is_checking:
                break
            
            self.update_status(f"Checking {host}... ({idx+1}/{len(hosts)})")
            result = self.check_host(host, count)
            results[host] = result
            self.update_tree_result(idx + 1, host, result)
        
        self.progress.stop()
        self.check_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.update_status(f"Completed checking {len(results)} host(s)")
        self.update_summary(results)
    
    def check_host(self, host: str, count: int) -> Dict:
        """Check packet loss for a specific host"""
        try:
            if self.os_type == "Windows":
                cmd = ["ping", "-n", str(count), host]
            else:
                cmd = ["ping", "-c", str(count), host]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return self.parse_ping_output(result.stdout, result.returncode)
        
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def parse_ping_output(self, output: str, returncode: int) -> Dict:
        """Parse ping output and extract statistics"""
        stats = {
            'success': True,
            'packets_sent': 0,
            'packets_received': 0,
            'packet_loss_percent': 0,
            'min_ms': 0,
            'max_ms': 0,
            'avg_ms': 0,
            'error': None
        }
        
        if returncode != 0 and "100%" not in output:
            return {'success': False, 'error': 'Host unreachable'}
        
        if self.os_type == "Windows":
            match = re.search(r'Packets: Sent = (\d+), Received = (\d+)', output)
            if match:
                stats['packets_sent'] = int(match.group(1))
                stats['packets_received'] = int(match.group(2))
            
            match = re.search(r'Lost = (\d+) \((\d+)%', output)
            if match:
                stats['packet_loss_percent'] = int(match.group(2))
            
            match = re.search(r'Minimum = (\d+)ms, Maximum = (\d+)ms, Average = (\d+)ms', output)
            if match:
                stats['min_ms'] = int(match.group(1))
                stats['max_ms'] = int(match.group(2))
                stats['avg_ms'] = int(match.group(3))
        else:
            match = re.search(r'(\d+) packets transmitted, (\d+) (?:packets )?received', output)
            if match:
                stats['packets_sent'] = int(match.group(1))
                stats['packets_received'] = int(match.group(2))
            
            match = re.search(r'(\d+(?:\.\d+)?)% (?:packet )?loss', output)
            if match:
                stats['packet_loss_percent'] = float(match.group(1))
            
            match = re.search(r'min/avg/max(?:/stddev)? = ([\d.]+)/([\d.]+)/([\d.]+)', output)
            if match:
                stats['min_ms'] = float(match.group(1))
                stats['avg_ms'] = float(match.group(2))
                stats['max_ms'] = float(match.group(3))
        
        return stats
    
    def get_status_text(self, loss_percent):
        """Get status text based on packet loss percentage"""
        if loss_percent == 0:
            return "Excellent"
        elif loss_percent < 1:
            return "Good"
        elif loss_percent < 5:
            return "Fair"
        else:
            return "Poor"
    
    def update_tree_result(self, idx, host, result):
        """Update the treeview with a result"""
        if result['success']:
            status = self.get_status_text(result['packet_loss_percent'])
            self.tree.insert('', 'end', text=str(idx), values=(
                host,
                status,
                f"{result['packet_loss_percent']:.1f}%",
                result['packets_sent'],
                result['packets_received'],
                f"{result['min_ms']:.0f}",
                f"{result['avg_ms']:.0f}",
                f"{result['max_ms']:.0f}"
            ))
        else:
            self.tree.insert('', 'end', text=str(idx), values=(
                host,
                "Error",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A",
                "N/A"
            ))
    
    def clear_results(self):
        """Clear all results from the treeview"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.summary_label.config(text="No results yet")
    
    def update_status(self, text):
        """Update status label"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_label.config(text=f"[{timestamp}] {text}")
        self.root.update_idletasks()
    
    def update_summary(self, results):
        """Update summary statistics"""
        if not results:
            return
        
        total = len(results)
        successful = sum(1 for r in results.values() if r['success'])
        avg_loss = sum(r['packet_loss_percent'] for r in results.values() if r['success']) / max(successful, 1)
        
        summary_text = f"Total: {total} | Successful: {successful} | Failed: {total - successful} | Avg Loss: {avg_loss:.1f}%"
        self.summary_label.config(text=summary_text)


def main():
    root = tk.Tk()
    app = PacketLossCheckerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
