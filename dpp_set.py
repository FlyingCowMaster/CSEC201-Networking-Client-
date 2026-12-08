#!/usr/bin/env python3
"""Send SET command(s) to a DPPServer.

Examples:
  python dpp_set.py 127.0.0.1 MODE DEADLOCK
  python dpp_set.py 127.0.0.1 PHILOSOPHERS 5 --port 5050 --reset
  python dpp_set.py 127.0.0.1 EAT 3 --show
"""
import argparse
import socket
import sys

SETTINGS = ("PHILOSOPHERS", "FORKS", "EAT", "THINK", "ROUNDS", "MODE")


def read_line(f):
    line = f.readline()
    if not line:
        raise ConnectionError("server closed the connection")
    return line.rstrip("\r\n")


def read_response(f):
    """Read one response; 210 responses are multiline and end with '.'."""
    first = read_line(f)
    lines = [first]
    if first.startswith("210 "):
        while True:
            line = read_line(f)
            if line == ".":
                break
            lines.append(line)
    return lines


def send_command(sock, f, command):
    sock.sendall((command + "\r\n").encode("ascii"))
    return read_response(f)


def main():
    p = argparse.ArgumentParser(description="Send a SET command to DPPServer")
    p.add_argument("host", help="server hostname or IP")
    p.add_argument("setting", type=str.upper, choices=SETTINGS)
    p.add_argument("value", help="value, e.g. 5 or NORMAL/DEADLOCK for MODE")
    p.add_argument("--port", type=int, default=5050)
    p.add_argument("--reset", action="store_true",
                   help="send RESET first (SET is rejected unless the server is IDLE)")
    p.add_argument("--show", action="store_true",
                   help="send SHOW afterwards to display the configuration")
    args = p.parse_args()

    try:
        with socket.create_connection((args.host, args.port), timeout=10) as sock:
            f = sock.makefile("r", encoding="ascii", newline="\n")
            print("<", read_response(f)[0])  # 220 greeting

            commands = []
            if args.reset:
                commands.append("RESET")
            commands.append(f"SET {args.setting} {args.value}")
            if args.show:
                commands.append("SHOW")

            ok = True
            for cmd in commands:
                print(">", cmd)
                resp = send_command(sock, f, cmd)
                for line in resp:
                    print("<", line)
                if resp[0][:1] in "45":
                    ok = False
                    break

            sock.sendall(b"QUIT\r\n")
            try:
                print("<", read_response(f)[0])
            except ConnectionError:
                pass
            return 0 if ok else 1
    except (OSError, ConnectionError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
