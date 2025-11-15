#!/usr/bin/env python3
"""
Simple psping-style port probe (keeps original sequential logic).

Usage:
    python3 psping_tool.py <host> <ports>

ports examples:
    80
    80,443,8080
    1-1024
    22,80,443,8000-8010

Output per port:
    Connected to {host} in {latency} ms. Port {port} is opened.
"""

import socket
import time
import sys
import re

# Simple terminal color helpers (won't break if terminal doesn't support colors)
RESET = "\033[0m"
BOLD = "\033[1m"
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"

BANNER = f"""{BOLD}{CYAN}
=== psping (sequential) ===
A tiny sequential TCP probe that measures latency per port.
{RESET}
"""

def parse_ports(spec: str):
    """
    Parse port specification string and return a sorted list of unique ports (ints).
    Accepts single ports, comma separated ports, and ranges (e.g. 1-1024).
    Raises ValueError for invalid specs.
    """
    if not spec or not spec.strip():
        raise ValueError("Empty port specification")

    parts = re.split(r"\s*,\s*", spec.strip())
    ports = set()
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            rng = part.split("-", 1)
            if len(rng) != 2 or not rng[0].isdigit() or not rng[1].isdigit():
                raise ValueError(f"Invalid range: '{part}'")
            start, end = int(rng[0]), int(rng[1])
            if start > end:
                raise ValueError(f"Range start greater than end: '{part}'")
            for p in range(start, end + 1):
                if 1 <= p <= 65535:
                    ports.add(p)
        else:
            if not part.isdigit():
                raise ValueError(f"Invalid port: '{part}'")
            p = int(part)
            if not (1 <= p <= 65535):
                raise ValueError(f"Port out of range (1-65535): {p}")
            ports.add(p)
    return sorted(ports)

def psping(scanHost, scanPort, timeout=1.0):
    """
    Attempt to connect to (scanHost, scanPort) and measure latency in ms.
    Returns a tuple: (success: bool, latency_or_message)
      - If success True, latency_or_message is latency in ms (float rounded to 2 decimals)
      - If failure False, latency_or_message is an error message string
    NOTE: keeps sequential logic (no threading).
    """
    try:
        startTime = time.perf_counter()
        # ensure we pass proper types
        s = socket.create_connection((scanHost, int(scanPort)), timeout=timeout)
        endTime = time.perf_counter()
        latency = (endTime - startTime) * 1000.0
        s.close()
        return True, round(latency, 2)
    except socket.timeout:
        return False, "timeout"
    except ConnectionRefusedError:
        return False, "connection refused"
    except KeyboardInterrupt:
        # Keep behavior graceful on Ctrl+C
        print(f"\n{YELLOW}Scan cancelled by user.{RESET}")
        sys.exit(1)
    except Exception as e:
        # Catch other socket / OS errors (e.g. network unreachable)
        return False, f"error: {e}"

def main():
    if len(sys.argv) < 3:
        print(f"{BOLD}Usage:{RESET} python3 {sys.argv[0]} <host> <ports>")
        print("Example: python3 psping_tool.py example.com 22,80,8000-8005")
        sys.exit(2)

    host = sys.argv[1]
    ports_spec = sys.argv[2]

    # lightweight validation of the port string (keeps same intent as original)
    stringPattern = r"^[\d,\-\s]+$"
    if not re.match(stringPattern, ports_spec):
        print(f"{RED}Invalid port specification.{RESET}")
        sys.exit(2)

    try:
        scan_ports = parse_ports(ports_spec)
    except ValueError as e:
        print(f"{RED}Input error:{RESET} {e}")
        sys.exit(2)

    if not scan_ports:
        print(f"{YELLOW}No ports to scan.{RESET}")
        sys.exit(1)

    print(BANNER)
    print(f"{BOLD}Target:{RESET} {host}    {BOLD}Ports to scan:{RESET} {len(scan_ports)}")
    print()

    for port in scan_ports:
        print(f"{CYAN}Probing {host}:{port}...{RESET}", end=" ", flush=True)
        success, result = psping(scanHost=host, scanPort=port, timeout=1.0)
        if success:
            latency = result
            print(f"{GREEN}Connected to {host} in {latency} ms. Port {port} is opened.{RESET}")
        else:
            # result is error message like "timeout" or "connection refused" or "error: <exc>"
            # Keep messaging clear instead of exiting the whole script (more user-friendly)
            msg = result
            if msg == "connection refused":
                print(f"{RED}❌ Connection to {host}:{port} refused.{RESET}")
            elif msg == "timeout":
                print(f"{RED}❌ A timeout has occurred while connecting to {host}:{port}.{RESET}")
            else:
                print(f"{RED}❌ {msg}{RESET}")

if __name__ == "__main__":
    main()
