#!/usr/bin/env python3
"""Sends commands to a dev server over RCON:  python tools/rcon.py "<command>" [...]

Expects the server on 127.0.0.1:25591 with password "devtest" (see README.md, "Testing").
"""
import socket
import struct
import sys


def packet(request_id, kind, body):
    data = struct.pack("<ii", request_id, kind) + body.encode("utf-8") + b"\x00\x00"
    return struct.pack("<i", len(data)) + data


def read(sock):
    size = struct.unpack("<i", sock.recv(4))[0]
    data = b""
    while len(data) < size:
        data += sock.recv(size - len(data))
    return struct.unpack("<ii", data[:8]) + (data[8:-2].decode("utf-8", "replace"),)


with socket.create_connection(("127.0.0.1", 25591), timeout=10) as sock:
    sock.sendall(packet(1, 3, "devtest"))
    read(sock)
    for number, command in enumerate(sys.argv[1:], start=2):
        sock.sendall(packet(number, 2, command))
        print(read(sock)[2])
