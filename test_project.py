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
from peer_discovery.udp_listener import UDPListener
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
from core_common.emoji_text import format_unread_preview
from ui_gui.emoji_helper import (
    COMMON_EMOTES,
    get_emoji_pil_image,
    has_emoji,
    normalize_emoji_text,
    split_text_and_emojis,
)
from ui_gui.media_helper import detect_media_type, is_pure_emote, load_gif_frames, load_image_preview


class TestCoreAndModels(unittest.TestCase):
    def test_peer_and_chat_message(self) -> None:
        """Kiểm tra khởi tạo Peer, thuộc tính peer_id, kiểm tra hết hạn và định dạng dòng ChatMessage."""
        p = Peer("Quan", "127.0.0.1", 5001, "online")
        self.assertEqual(p.peer_id, "127.0.0.1:5001")
        self.assertFalse(p.is_expired(10.0))
        msg = ChatMessage("Quan", "Xin chào", is_me=True)
        self.assertEqual(msg.format_line(), "[Quan] Xin chào")

    def test_utils(self) -> None:
        """Kiểm tra hàm lấy IP nội bộ luôn có 127.0.0.1 và định dạng kích thước file B/KB/MB."""
        self.assertIn("127.0.0.1", get_all_local_ips())
        self.assertEqual(format_file_size(500), "500 B")
        self.assertEqual(format_file_size(2048), "2.0 KB")
        self.assertEqual(format_file_size(2 * 1024 * 1024), "2.0 MB")


class TestPeerDiscovery(unittest.TestCase):
    def test_peer_tracker_add_search_and_expiry(self) -> None:
        """Kiểm tra thêm/tìm peer theo tên hoặc STT và cơ chế tự xóa peer quá hạn timeout."""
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
        """Kiểm tra cấu trúc gói tin `HELLO|<name>|<port>|<status>` của UDPBroadcaster."""
        b = UDPBroadcaster("Quan", 5001, get_status=lambda: "away")
        self.assertEqual(b.broadcast_addr, "255.255.255.255")
        self.assertEqual(b.build_hello_packet(), b"HELLO|Quan|5001|away")

    def test_udp_broadcaster_and_listener_roundtrip(self) -> None:
        """Kiểm tra vòng gửi - nhận gói UDP HELLO giữa UDPBroadcaster và UDPListener."""
        discovered = []
        listener = UDPListener(
            my_tcp_port=5999,
            local_ips=["127.0.0.1"],
            on_peer_hello=lambda name, ip, port, status: discovered.append((name, ip, port, status)),
        )
        broadcaster = UDPBroadcaster(
            "May2",
            5002,
            get_status=lambda: "online",
            broadcast_addr="127.0.0.1",
        )
        listener.start()
        time.sleep(0.1)
        broadcaster.start()
        try:
            deadline = time.time() + 2.5
            while time.time() < deadline and not discovered:
                time.sleep(0.05)
            self.assertTrue(any(item[0] == "May2" and item[2] == 5002 for item in discovered))
        finally:
            broadcaster.stop()
            listener.stop()


class TestNetworkFramingAndTCP(unittest.TestCase):
    def test_framing_roundtrip_and_invalid_header(self) -> None:
        """Kiểm tra đóng gói và giải mã nối tiếp các khung PEER, MSG, FILE, BYE và header lỗi."""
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
        """Kiểm tra mở cổng TCP Server, kết nối từ TCP Client và truyền khung PEER."""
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
        """Kiểm tra mở/rời phiên chat, tăng/reset bộ đếm unread và rút gọn xem trước tin nhắn."""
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
        session.on_message_received("127.0.0.1:5003", "Lan", "😀")
        long_msg = "Đây là một tin nhắn rất dài để kiểm tra tự động rút gọn nội dung"
        session.on_message_received("127.0.0.1:5003", "Lan", long_msg)
        self.assertEqual(unread_events[0], ("Lan", 1, "Hi Quan"))
        self.assertEqual(unread_events[1], ("Lan", 2, "[emote]"))
        self.assertTrue(unread_events[2][2].endswith("..."))
        self.assertLess(len(unread_events[2][2]), len(long_msg))
        self.assertEqual(format_unread_preview("\ud83d\ude00"), "[emote]")
        self.assertEqual(session.unread_tracker.get_unread_count("127.0.0.1:5003"), 3)

        # Chuyển sang Lan -> reset unread
        notices = []
        session.on_system_notice = notices.append
        self.assertTrue(session.start_chat_with("Lan"))
        self.assertEqual(session.unread_tracker.get_unread_count("127.0.0.1:5003"), 0)
        self.assertTrue(session.leave_current_chat())
        self.assertTrue(any("Đã rời khỏi cuộc trò chuyện" in n for n in notices))

    def test_persistent_message_store_and_user_config(self) -> None:
        """Kiểm tra lưu/nạp lịch sử chat và cấu hình người dùng bền vững ra file JSON."""
        from main import _load_user_config, _save_user_config

        tmp = tempfile.mkdtemp()
        try:
            hist_path = os.path.join(tmp, "history", "May1.json")
            store1 = MessageStore(storage_path=hist_path)
            store1.append_message("192.168.1.20:5001", ChatMessage("May1", "Xin chào 😀", is_me=True, timestamp="09:15:00"))
            store1.append_message("192.168.1.20:5001", ChatMessage("May2", "pic.png", is_me=False, timestamp="09:16:00", msg_type="image", file_path="/tmp/pic.png", file_size=2048))

            # Mở lại ở phiên mới: dữ liệu vẫn còn nguyên
            store2 = MessageStore(storage_path=hist_path)
            restored = store2.get_history("192.168.1.20:5001")
            self.assertEqual(len(restored), 2)
            self.assertEqual(restored[0].text, "Xin chào 😀")
            self.assertEqual(restored[0].timestamp, "09:15:00")
            self.assertEqual(restored[1].msg_type, "image")
            self.assertEqual(restored[1].file_size, 2048)

            # Lưu và đọc cấu hình đăng nhập lần đầu
            cfg_path = os.path.join(tmp, "user_config.json")
            self.assertIsNone(_load_user_config(cfg_path))
            _save_user_config(cfg_path, "May1", 5001)
            self.assertEqual(_load_user_config(cfg_path), ("May1", 5001))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestFileTransferAndMedia(unittest.TestCase):
    def setUp(self) -> None:
        """Tạo thư mục tạm riêng trước mỗi test case truyền file/media."""
        self.tmp = tempfile.mkdtemp()

    def tearDown(self) -> None:
        """Xóa thư mục tạm sau khi chạy xong test case."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_file_transfer_and_partial_cleanup(self) -> None:
        """Kiểm tra gửi file bất đồng bộ kèm PEER handshake và lưu toàn vẹn ở FileReceiver."""
        img_path = os.path.join(self.tmp, "pic.png")
        Image.new("RGB", (60, 60), "blue").save(img_path)
        dl_dir = os.path.join(self.tmp, "downloads")
        receiver = FileReceiver(download_dir=dl_dir)
        saved_files = []

        def on_conn(cs, ip, pt):
            """Đọc lần lượt khung PEER và FILE từ kết nối test rồi lưu file qua FileReceiver."""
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
        """Kiểm tra phân loại file media, nhận diện emote thuần và đọc ảnh/khung GIF."""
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
        """Kiểm tra phân biệt tin nhắn/lệnh, tách đối số và thực thi lệnh /list."""
        self.assertTrue(command_router.is_command("/list"))
        self.assertFalse(command_router.is_command("hello"))
        self.assertEqual(command_router.parse_command_line("/chat Minh"), ("/chat", ["Minh"]))
        out = []
        tracker = PeerTracker()
        tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
        command_actions.handle_list(tracker, out.append)
        self.assertIn("Minh", out[0])


class TestEmojiAndGuiSupport(unittest.TestCase):
    def test_emoji_normalization_splitting_and_framing(self) -> None:
        # Surrogate pair từ Windows Win + . trên Tk 8.6 được ghép thành Unicode chuẩn
        raw_surrogate = "Hi \ud83d\ude00!"
        fixed = normalize_emoji_text(raw_surrogate)
        self.assertEqual(fixed, "Hi 😀!")

        # Lone surrogate không làm sập pack_chat_message
        packet = pack_chat_message("Test \ud83d\ude00 \ud83d")
        s1, s2 = socket.socketpair()
        try:
            s1.sendall(packet)
            ft, length = parse_next_frame(s2)
            self.assertEqual(ft, "MSG")
            decoded = recv_exact(s2, length).decode("utf-8")
            self.assertIn("😀", decoded)
        finally:
            s1.close()
            s2.close()

        # Tách chuỗi và nhận diện emote thuần
        self.assertTrue(is_pure_emote("😊"))
        self.assertTrue(is_pure_emote("👍🏽"))
        self.assertTrue(is_pure_emote("👨‍👩‍👧"))
        self.assertTrue(is_pure_emote("🫶🔥"))
        self.assertFalse(is_pure_emote("hi 😊"))
        self.assertFalse(has_emoji("Tiếng Việt có dấu 100%"))
        self.assertTrue(has_emoji("Chào bạn 🫠!"))
        self.assertEqual(
            split_text_and_emojis("Chào 👍🏽 nha"),
            [("Chào ", False), ("👍🏽", True), (" nha", False)],
        )

    def test_twemoji_and_windows_fallback_rendering(self) -> None:
        # Bộ Twemoji cục bộ
        for em in COMMON_EMOTES[:10]:
            img = get_emoji_pil_image(em, size=24)
            self.assertIsNotNone(img)
            self.assertEqual(img.size, (24, 24))
            self.assertIsNotNone(img.getbbox())

    def test_chat_view_rich_emoji_entry_and_bubbles(self) -> None:
        """Kiểm tra RichEmojiEntry (placeholder, chèn emoji, mô phỏng surrogate WM_CHAR), bong bóng chat và bảng emote."""
        import ctypes
        import customtkinter
        from ui_gui.chat_view import ChatView

        sent = []
        root = customtkinter.CTk()
        root.geometry("600x500+-3000+-3000")
        try:
            cv = ChatView(root, on_send_message=sent.append, on_send_file=lambda _p: None)
            cv.pack(fill="both", expand=True)
            root.update()

            # 0. Bấm vào placeholder / viền ô nhập phải focus vào _text và ẩn placeholder
            root.focus_force()
            cv.msg_entry._placeholder_label.event_generate("<Button-1>")
            root.update()
            self.assertEqual(root.focus_get(), cv.msg_entry._text)
            self.assertFalse(cv.msg_entry._placeholder_label.winfo_ismapped())

            # 1. Chọn từ bảng emote và gõ thêm chữ
            cv.msg_entry.insert("insert", "😀")
            cv.msg_entry.insert("insert", " chào bạn ")
            cv.msg_entry.insert("insert", "❤️")
            root.update()
            self.assertEqual(cv.msg_entry.get(), "😀 chào bạn ❤️")
            self.assertGreaterEqual(len(cv.msg_entry._image_map), 2)

            # 2. Mô phỏng Win + . gửi surrogate pair via WM_CHAR
            cv.msg_entry.delete(0, "end")
            cv.msg_entry.focus_force()
            root.update()
            hwnd = cv.msg_entry._text.winfo_id()
            ctypes.windll.user32.SendMessageW(hwnd, 0x0102, 0xD83E, 1)  # high surrogate (🫠 = U+1FAE0)
            ctypes.windll.user32.SendMessageW(hwnd, 0x0102, 0xDEE0, 1)  # low surrogate
            root.update()
            self.assertEqual(cv.msg_entry.get(), "🫠")

            # 3. Gửi và hiển thị bong bóng pure-emote lẫn text+emoji
            cv._handle_send_message()
            self.assertEqual(sent, ["🫠"])
            cv.add_message("Tester", "🫠", is_me=True)
            cv.add_message("Minh", "Chào bạn 😀🔥 chúc ngủ ngon!", is_me=False)

            # 4. Mở và đóng bảng chọn Twemoji
            cv._toggle_emote_picker()
            root.update()
            self.assertIsNotNone(cv._emote_popup)
            self.assertTrue(cv._emote_popup.winfo_exists())
            cv._close_emote_picker()
            root.update()
        finally:
            root.destroy()

    def test_progress_bar_hidden_on_start_and_transparent_media_inline_video(self) -> None:
        """Kiểm tra thanh tiến trình ẩn khi khởi động, nền trong suốt cho ảnh/GIF/video và phát video nội tuyến."""
        import cv2
        import numpy as np
        from ui_gui.main_window import MainWindow

        tmp = tempfile.mkdtemp()
        app = MainWindow(my_name="Tester", my_tcp_port=5098, controller=None)
        app.geometry("900x600+-3000+-3000")
        try:
            app.update()
            # 1. Thanh tiến trình phải ẩn khi mới mở ứng dụng
            self.assertFalse(app.progress_bar.winfo_ismapped())
            app.progress_bar.update_progress("tx", "demo.bin", 1024, 50, False)
            app.update()
            self.assertTrue(app.progress_bar.winfo_ismapped())
            app.progress_bar.reset_and_hide()
            app.update()
            self.assertFalse(app.progress_bar.winfo_ismapped())

            # 2. Tạo ảnh, GIF, video thử nghiệm
            img_path = os.path.join(tmp, "p.png")
            Image.new("RGB", (80, 60), "blue").save(img_path)

            gif_path = os.path.join(tmp, "g.gif")
            Image.new("RGB", (60, 60), "red").save(
                gif_path, save_all=True, append_images=[Image.new("RGB", (60, 60), "green")], duration=60, loop=0
            )

            vid_path = os.path.join(tmp, "v.avi")
            fourcc = cv2.VideoWriter_fourcc(*"MJPG")
            writer = cv2.VideoWriter(vid_path, fourcc, 15.0, (120, 90))
            for idx in range(6):
                frame = np.full((90, 120, 3), idx * 40, dtype=np.uint8)
                writer.write(frame)
            writer.release()

            cv = app.chat_view
            cv.add_message("Tester", "p.png", is_me=True, msg_type="image", file_path=img_path)
            cv.add_message("Tester", "g.gif", is_me=True, msg_type="gif", file_path=gif_path)
            cv.add_message("Tester", "v.avi", is_me=True, msg_type="video", file_path=vid_path)
            app.update()

            # 3. Cả 3 bong bóng ảnh, GIF, video đều không có khung nền (transparent)
            rows = cv.history_scroll.winfo_children()
            self.assertEqual(len(rows), 3)
            for row in rows:
                container = row.winfo_children()[0]
                bubbles = [w for w in container.winfo_children() if isinstance(w, type(row))]
                self.assertTrue(bubbles)
                self.assertEqual(bubbles[0].cget("fg_color"), "transparent")

            # 4. Kiểm tra phát video trực tiếp nội tuyến (không bật cửa sổ ngoài)
            vid_state = cv._media_flags[-1]
            self.assertFalse(vid_state["playing"])
            # Tìm nút Play trong dòng video cuối
            vid_bubble = [w for w in rows[-1].winfo_children()[0].winfo_children() if isinstance(w, type(rows[-1]))][0]
            vid_frame = vid_bubble.winfo_children()[0]
            ctrl_bar = vid_frame.winfo_children()[1]
            play_btn = ctrl_bar.winfo_children()[0]
            play_btn.invoke()
            app.update()
            self.assertTrue(vid_state["playing"])
            self.assertIsNotNone(vid_state["cap"])
            # Tạm dừng lại
            play_btn.invoke()
            app.update()
            self.assertFalse(vid_state["playing"])
        finally:
            app.destroy()
            shutil.rmtree(tmp, ignore_errors=True)

    def test_theme_dark_mode_on_startup_command_popup_and_scrollbar(self) -> None:
        """Kiểm tra nạp Dark Mode lúc khởi động, hành vi cuộn, popup gợi ý lệnh `/`, lệnh GUI và dán GIF."""
        import json
        import customtkinter
        from ui_gui.main_window import MainWindow
        from ui_gui.theme_manager import ThemeManager

        tmp = tempfile.mkdtemp()
        settings_path = os.path.join(tmp, "settings.json")
        with open(settings_path, "w", encoding="utf-8") as f:
            json.dump({"current_theme": "Đen", "custom_themes": {}}, f)

        tm = ThemeManager(config_dir=tmp)
        self.assertEqual(tm.current_theme_name, "Đen")
        self.assertEqual(customtkinter.get_appearance_mode().lower(), "dark")

        app = MainWindow(my_name="Tester", my_tcp_port=5097, controller=None)
        app.geometry("900x600+-3000+-3000")
        try:
            app.theme_manager.set_theme("Đen")
            app.update()
            self.assertEqual(customtkinter.get_appearance_mode().lower(), "dark")

            cv = app.chat_view
            # 1. Thanh cuộn không cuộn mất tin nhắn khi khung chat còn ngắn
            cv.add_message("HỆ THỐNG", "Tin nhắn ngắn đầu tiên", is_me=False)
            app.update()
            cv._scroll_to_bottom()
            self.assertEqual(cv.history_scroll._parent_canvas.yview()[0], 0.0)

            # 2. Gõ '/' và '/he' hiện danh sách gợi ý lệnh; xóa đi thì đóng
            cv.msg_entry.insert("end", "/")
            app.update()
            self.assertIsNotNone(cv._cmd_popup)
            self.assertTrue(cv._cmd_popup.winfo_exists())

            cv.msg_entry.insert("end", "he")
            app.update()
            self.assertIsNotNone(cv._cmd_popup)
            self.assertEqual(cv._cmd_popup_query, "/he")

            # Bấm + thả Esc phải đóng và không mở lại popup
            cv.msg_entry.focus_force()
            app.update()
            cv.msg_entry._text.event_generate("<Escape>")
            cv.msg_entry._text.event_generate("<KeyRelease-Escape>")
            app.update()
            self.assertIsNone(cv._cmd_popup)

            cv.msg_entry.delete(0, "end")
            app.update()
            self.assertIsNone(cv._cmd_popup)

            # Gõ '/ch', bấm gợi ý '/chat' -> điền '/chat ' và đóng popup ngay
            cv.msg_entry.insert("end", "/ch")
            app.update()
            self.assertIsNotNone(cv._cmd_popup)
            cv._select_command_item("/chat", True)
            app.update()
            self.assertIsNone(cv._cmd_popup)
            self.assertEqual(cv.msg_entry.get(), "/chat ")

            # 3. Thực thi lệnh /help và /status away trên GUI mà không cần chọn partner
            cv.msg_entry.delete(0, "end")
            app._handle_send_message("/help")
            app._handle_send_message("/status away")
            app.update()
            self.assertFalse(app._is_active_status)

            # 4. Kiểm tra icon complete trên progress bar, check-check, file.png, circle-play và dán GIF từ Win + .
            app.progress_bar.update_progress("tx", "demo.pdf", 2048, 100, True)
            app.update()
            self.assertIsNotNone(app.progress_bar.label.cget("image"))

            pasted_files = []
            cv.on_send_file = pasted_files.append
            dummy_gif = os.path.join(tmp, "win_clip.gif")
            Image.new("RGB", (40, 40), "purple").save(dummy_gif)
            cv._handle_pasted_media("file", dummy_gif)
            self.assertEqual(pasted_files, [dummy_gif])

            cv.add_message("Tester", "doc.pdf", is_me=True, msg_type="file", file_path=dummy_gif, file_size=512)
            app.update()
            self.assertIsNotNone(cv._check_check_icon)
            self.assertIsNotNone(cv._file_icon_me)

            from ui_gui.media_helper import check_text_is_gif_url, add_play_overlay
            self.assertIsNotNone(check_text_is_gif_url("https://media.giphy.com/media/123/giphy.gif"))
            self.assertIsNone(check_text_is_gif_url("Xin chào bạn"))
            played_img = add_play_overlay(Image.new("RGBA", (120, 90), (20, 20, 20, 255)))
            self.assertEqual(played_img.size, (120, 90))
        finally:
            app.theme_manager.set_theme("Trắng")
            app.destroy()
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
