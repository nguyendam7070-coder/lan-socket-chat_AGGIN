# core_common/constants.py
import os
import sys

UDP_PORT = 9999
BROADCAST_INTERVAL = 3.0
CHUNK_SIZE = 65536
PEER_TIMEOUT = 10.0
if getattr(sys, "frozen", False):
    DOWNLOAD_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "LANMESS")
else:
    DOWNLOAD_DIR = "downloads"
