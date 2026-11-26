"""
Bộ kiểm thử tự động toàn diện (Test Suite) cho dự án LAN Chat & File Sharing.
Chạy bằng: ..\.venv\Scripts\python.exe -m unittest test_project.py -v
"""

import os
import shutil
import socket
import tempfile
import time
import unittest
from PIL import Image

from core_common.models import ChatMessage, Peer
from core_common.utils import format_file_size, get_all_local_ips
from peer_discovery.peer_tracker import PeerTracker
from peer_discovery.udp_broadcaster import UDPBroadcaster
from network_framing.protocol_packer import (
    pack_bye_message,
    pack_chat_message,
    pack_file_header,
    pack_peer_handshake,
)
from network_framing.protocol_parser import parse_next_frame
from network_framing.socket_reader import recv_exact
from tcp_transport.tcp_client import connect_to_peer
from tcp_transport.tcp_server import start_tcp_server, stop_tcp_server
from chat_management.message_store import MessageStore
from chat_management.session_manager import SessionManager
from chat_management.unread_tracker import UnreadTracker
from file_transfer.file_receiver import FileReceiver
from file_transfer.file_sender import send_file_async
from command_handler import command_actions, command_router
from ui_gui.media_helper import detect_media_type, is_pure_emote, load_gif_frames, load_image_preview


class TestCoreAndModels(unittest.TestCase):
    def test_peer_and_chat_message(self) -> None:
        p = Peer("Quan", "127.0.0.1", 5001, "online")
        self.assertEqual(p.peer_id, "127.0.0.1:5001")
        self.assertFalse(p.is_expired(10.0))
        msg = ChatMessage("Quan", "Xin chào", is_me=True)
        self.assertEqual(msg.format_line(), "[Quan] Xin chào")

    def test_utils(self) -> None:
        self.assertIn("127.0.0.1", get_all_local_ips())
        self.assertEqual(format_file_size(500), "500 B")
        self.assertEqual(format_file_size(2048), "2.0 KB")
        self.assertEqual(format_file_size(2 * 1024 * 1024), "2.0 MB")


class TestPeerDiscovery(unittest.TestCase):
    def test_peer_tracker_add_search_and_expiry(self) -> None:
        offline_events = []
        tracker = PeerTracker(timeout=0.4, on_peer_offline=offline_events.append)
        tracker.start()
        try:
            tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
            tracker.add_or_update_peer("Lan", "127.0.0.1", 5003, "away")
            self.assertEqual(len(tracker.get_online_peers()), 2)
            self.assertEqual(tracker.get_peer_by_name_or_index("minh").tcp_port, 5002)
            self.assertEqual(tracker.get_peer_by_name_or_index("1").name, "Lan")
            time.sleep(1.5)
            self.assertEqual(len(tracker.get_online_peers()), 0)
            self.assertEqual(len(offline_events), 2)
        finally:
            tracker.stop()

    def test_udp_broadcaster_packet(self) -> None:
        b = UDPBroadcaster("Quan", 5001, get_status=lambda: "away")
        self.assertEqual(b.build_hello_packet(), b"HELLO|Quan|5001|away")


class TestNetworkFramingAndTCP(unittest.TestCase):
    def test_framing_roundtrip_and_invalid_header(self) -> None:
        s1, s2 = socket.socketpair()
        try:
            payload = (
                pack_peer_handshake("Quan", 5001)
                + pack_chat_message("Tiếng Việt có dấu 100%")
                + pack_file_header("demo.png", 1234)
                + pack_bye_message()
                + b"MSG|not_int|"
            )
            s1.sendall(payload)
            self.assertEqual(parse_next_frame(s2), ("PEER", ("Quan", 5001)))
            ft, length = parse_next_frame(s2)
            self.assertEqual(ft, "MSG")
            self.assertEqual(recv_exact(s2, length).decode("utf-8"), "Tiếng Việt có dấu 100%")
            self.assertEqual(parse_next_frame(s2), ("FILE", ("demo.png", 1234)))
            self.assertEqual(parse_next_frame(s2), ("BYE", None))
            self.assertIsNone(parse_next_frame(s2))
        finally:
            s1.close()
            s2.close()

    def test_tcp_server_and_client(self) -> None:
        received = []
        srv = start_tcp_server(5120, lambda cs, ip, pt: (received.append(parse_next_frame(cs)), cs.close()))
        self.assertIsNotNone(srv)
        try:
            cli = connect_to_peer("127.0.0.1", 5120, timeout=1.0)
            self.assertIsNotNone(cli)
            cli.sendall(pack_peer_handshake("Minh", 5002))
            cli.close()
            time.sleep(0.15)
            self.assertEqual(received, [("PEER", ("Minh", 5002))])
        finally:
            stop_tcp_server(srv)


class TestChatManagement(unittest.TestCase):
    def test_session_history_and_unread(self) -> None:
        tracker = PeerTracker()
        tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
        tracker.add_or_update_peer("Lan", "127.0.0.1", 5003, "online")
        sent = []
        unread_events = []
        session = SessionManager(
            my_name="Quan",
            peer_tracker=tracker,
            message_store=MessageStore(),
            unread_tracker=UnreadTracker(),
            send_network_message_func=lambda p, t: (sent.append((p.name, t)), True)[1],
            on_unread_notification=lambda n, pid, c, txt: unread_events.append((n, c, txt)),
        )
        self.assertTrue(session.start_chat_with("Minh"))
        self.assertTrue(session.send_chat_message("Hello Minh"))
        self.assertEqual(sent, [("Minh", "Hello Minh")])

        # Tin nhắn từ người thứ 3 (Lan) tăng unread
        session.on_message_received("127.0.0.1:5003", "Lan", "Hi Quan")
        self.assertEqual(unread_events, [("Lan", 1, "Hi Quan")])
        self.assertEqual(session.unread_tracker.get_unread_count("127.0.0.1:5003"), 1)

        # Chuyển sang Lan -> reset unread
        self.assertTrue(session.start_chat_with("Lan"))
        self.assertEqual(session.unread_tracker.get_unread_count("127.0.0.1:5003"), 0)
        self.assertTrue(session.leave_current_chat())


class TestFileTransferAndMedia(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.mkdtemp()

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_file_transfer_and_partial_cleanup(self) -> None:
        img_path = os.path.join(self.tmp, "pic.png")
        Image.new("RGB", (60, 60), "blue").save(img_path)
        dl_dir = os.path.join(self.tmp, "downloads")
        receiver = FileReceiver(download_dir=dl_dir)
        saved_files = []

        def on_conn(cs, ip, pt):
            f1 = parse_next_frame(cs)
            f2 = parse_next_frame(cs)
            if f1 and f2 and f2[0] == "FILE":
                saved = receiver.receive_file(cs, f2[1][0], f2[1][1])
                saved_files.append((f1[1][0], saved))
            cs.close()

        srv = start_tcp_server(5121, on_conn)
        try:
            th = send_file_async(img_path, "127.0.0.1", 5121, sender_name="Quan", sender_tcp_port=5001)
            th.join(timeout=5.0)
            time.sleep(0.15)
            self.assertEqual(len(saved_files), 1)
            self.assertEqual(saved_files[0][0], "Quan")
            self.assertTrue(os.path.isfile(saved_files[0][1]))
        finally:
            stop_tcp_server(srv)

    def test_media_helper_detection_and_gif(self) -> None:
        self.assertEqual(detect_media_type("a.png"), "image")
        self.assertEqual(detect_media_type("a.gif"), "gif")
        self.assertEqual(detect_media_type("a.mp4"), "video")
        self.assertEqual(detect_media_type("a.pdf"), "file")
        self.assertTrue(is_pure_emote("😊"))
        self.assertFalse(is_pure_emote("hi 😊"))

        gif_path = os.path.join(self.tmp, "anim.gif")
        f1 = Image.new("RGB", (50, 50), "red")
        f2 = Image.new("RGB", (50, 50), "green")
        f1.save(gif_path, save_all=True, append_images=[f2], duration=60, loop=0)
        frames, delays = load_gif_frames(gif_path)
        self.assertEqual(len(frames), 2)
        self.assertEqual(len(delays), 2)
        img_path = os.path.join(self.tmp, "p.png")
        f1.save(img_path)
        self.assertIsNotNone(load_image_preview(img_path))


class TestCommands(unittest.TestCase):
    def test_command_router_and_actions(self) -> None:
        self.assertTrue(command_router.is_command("/list"))
        self.assertFalse(command_router.is_command("hello"))
        self.assertEqual(command_router.parse_command_line("/chat Minh"), ("/chat", ["Minh"]))
        out = []
        tracker = PeerTracker()
        tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
        command_actions.handle_list(tracker, out.append)
        self.assertIn("Minh", out[0])


if __name__ == "__main__":
    unittest.main()
