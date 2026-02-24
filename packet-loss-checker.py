#!/usr/bin/env python3
"""
Packet Loss Checker Tool
Checks packet loss to specified hosts using ping
"""

import subprocess
import re
import sys
import platform
from typing import Dict, Tuple

class PacketLossChecker:
    def __init__(self, count: int = 4):
        """
        Initialize the packet loss checker
        
        Args:
            count: Number of ping packets to send (default: 4)
        """
        self.count = count
        self.os_type = platform.system()
        
    def check_host(self, host: str) -> Dict:
        """
        Check packet loss for a specific host
        
        Args:
            host: Hostname or IP address to ping
            
        Returns:
            Dictionary with packet loss statistics
        """
        try:
            if self.os_type == "Windows":
                cmd = ["ping", "-n", str(self.count), host]
            else:  # Linux/macOS
                cmd = ["ping", "-c", str(self.count), host]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return self._parse_ping_output(result.stdout, result.returncode)
        
        except subprocess.TimeoutExpired:
            return {
                'host': host,
                'success': False,
                'error': 'Ping timeout'
            }
        except Exception as e:
            return {
                'host': host,
                'success': False,
                'error': str(e)
            }
    
    def _parse_ping_output(self, output: str, returncode: int) -> Dict:
        """Parse ping output and extract packet loss statistics"""
        
        if returncode != 0 and "100%" not in output:
            return {
                'success': False,
                'error': 'Host unreachable or invalid'
            }
        
        stats = {
            'success': True,
            'packets_sent': 0,
            'packets_received': 0,
            'packet_loss_percent': 0,
            'min_ms': 0,
            'max_ms': 0,
            'avg_ms': 0,
            'stddev_ms': 0
        }
        
        # Parse Windows ping output
        if self.os_type == "Windows":
            # Extract packets sent/received
            match = re.search(r'Packets: Sent = (\d+), Received = (\d+)', output)
            if match:
                stats['packets_sent'] = int(match.group(1))
                stats['packets_received'] = int(match.group(2))
            
            # Extract packet loss percentage
            match = re.search(r'Lost = (\d+) \((\d+)%', output)
            if match:
                stats['packet_loss_percent'] = int(match.group(2))
            
            # Extract timing stats
            match = re.search(r'Minimum = (\d+)ms, Maximum = (\d+)ms, Average = (\d+)ms', output)
            if match:
                stats['min_ms'] = int(match.group(1))
                stats['max_ms'] = int(match.group(2))
                stats['avg_ms'] = int(match.group(3))
        
        # Parse Linux/macOS ping output
        else:
            # Extract packets sent/received
            match = re.search(r'(\d+) packets transmitted, (\d+) (?:packets )?received', output)
            if match:
                stats['packets_sent'] = int(match.group(1))
                stats['packets_received'] = int(match.group(2))
            
            # Extract packet loss percentage
            match = re.search(r'(\d+(?:\.\d+)?)% (?:packet )?loss', output)
            if match:
                stats['packet_loss_percent'] = float(match.group(1))
            
            # Extract timing stats
            match = re.search(r'min/avg/max(?:/stddev)? = ([\d.]+)/([\d.]+)/([\d.]+)(?:/([\d.]+))?', output)
            if match:
                stats['min_ms'] = float(match.group(1))
                stats['avg_ms'] = float(match.group(2))
                stats['max_ms'] = float(match.group(3))
                if match.group(4):
                    stats['stddev_ms'] = float(match.group(4))
        
        return stats
    
    def check_multiple_hosts(self, hosts: list) -> Dict[str, Dict]:
        """
        Check packet loss for multiple hosts
        
        Args:
            hosts: List of hostnames or IP addresses
            
        Returns:
            Dictionary mapping hosts to their statistics
        """
        results = {}
        for host in hosts:
            print(f"Checking {host}...", end=" ", flush=True)
            results[host] = self.check_host(host)
            if results[host]['success']:
                loss = results[host]['packet_loss_percent']
                print(f"Loss: {loss}%")
            else:
                print(f"Failed: {results[host].get('error', 'Unknown error')}")
        
        return results
    
    def print_report(self, results: Dict):
        """Print a formatted report of packet loss results"""
        print("\n" + "="*60)
        print("PACKET LOSS REPORT")
        print("="*60)
        
        for host, stats in results.items():
            print(f"\nHost: {host}")
            if stats['success']:
                print(f"  Packets Sent:    {stats['packets_sent']}")
                print(f"  Packets Received: {stats['packets_received']}")
                print(f"  Packet Loss:     {stats['packet_loss_percent']}%")
                print(f"  Min RTT:         {stats['min_ms']}ms")
                print(f"  Avg RTT:         {stats['avg_ms']}ms")
                print(f"  Max RTT:         {stats['max_ms']}ms")
                
                # Simple health assessment
                loss = stats['packet_loss_percent']
                if loss == 0:
                    status = "✓ Excellent"
                elif loss < 1:
                    status = "✓ Good"
                elif loss < 5:
                    status = "⚠ Fair"
                else:
                    status = "✗ Poor"
                print(f"  Status:          {status}")
            else:
                print(f"  Error: {stats.get('error', 'Unknown error')}")
        
        print("\n" + "="*60)


def main():
    if len(sys.argv) < 2:
        print("Usage: python packet-loss-checker.py <host1> [host2] ... [--count N]")
        print("\nExamples:")
        print("  python packet-loss-checker.py 8.8.8.8")
        print("  python packet-loss-checker.py google.com 8.8.8.8 1.1.1.1")
        print("  python packet-loss-checker.py 8.8.8.8 --count 10")
        sys.exit(1)
    
    # Parse arguments
    hosts = []
    count = 4
    
    for arg in sys.argv[1:]:
        if arg == "--count" and sys.argv.index(arg) + 1 < len(sys.argv):
            count = int(sys.argv[sys.argv.index(arg) + 1])
        elif not arg.startswith("--"):
            hosts.append(arg)
    
    if not hosts:
        print("Error: No hosts specified")
        sys.exit(1)
    
    # Run packet loss checker
    checker = PacketLossChecker(count=count)
    results = checker.check_multiple_hosts(hosts)
    checker.print_report(results)


if __name__ == "__main__":
    main()
