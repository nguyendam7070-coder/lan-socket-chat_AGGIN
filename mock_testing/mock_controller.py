"""
Module: mock_testing/mock_controller.py
Mục đích: Giả lập bộ điều khiển logic với 3 người bạn ảo (Minh, Lan, Huy) để test UI mà không cần mạng LAN.

Thư viện cần dùng (Imports):
- `time`, `threading`, `logging`, `typing`, `core_common.models`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `MockController`:
• `get_online_peers_list() -> List[Peer]`
  - Cung cấp danh sách 3 bạn ảo (Minh, Lan, Huy) với trạng thái online, away.
• `start_chat_with(target_name_or_index: str) -> Optional[Peer]`
  - Giả lập chọn đối tác trò chuyện.
• `send_chat_message(text: str) -> None`
  - Tự động tạo phản hồi tin nhắn giả sau 1–2 giây để kiểm tra hiển thị UI.
• `simulate_file_transfer(filename: str) -> threading.Thread`
  - Giả lập tiến trình gửi/nhận file 0% ... 100% để kiểm thử thanh tiến trình.
"""

import sys
import os
import time
import random
import threading
from typing import Optional, List, Callable

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.models import Peer, ChatMessage
from peer_discovery.peer_tracker import PeerTracker
from chat_management.message_store import MessageStore
from chat_management.unread_tracker import UnreadTracker
from chat_management.session_manager import SessionManager


class MockController:
    """
    Bộ điều khiển giả lập giúp Thành viên C (Khánh - GUI) và Thành viên A (Nguyên - CLI)
    có thể chạy và kiểm thử toàn bộ giao diện, hiệu ứng âm thanh, chuông unread,
    thanh progress bar mà không cần đến mạng LAN hoặc mở nhiều máy tính.
    """

    MOCK_RESPONSES = [
        "Chào bạn! Mình nghe rõ nhé.",
        "Tin nhắn đã nhận được rồi nha!",
        "Tuyệt vời, phần mềm chạy mượt lắm bạn ơi.",
        "Đang làm bài tập lớn Mạng Máy Tính nè.",
        "OK bạn, tí mình gửi tài liệu lại cho nhé!",
        "Test chức năng chat tiếng Việt có dấu: Ắ, Ằ, Ộ, Ễ, Ỷ...",
    ]

    def __init__(
        self,
        my_name: str = "Tester",
        on_peers_updated: Optional[Callable[[List[Peer]], None]] = None,
        on_partner_changed: Optional[Callable[[Optional[Peer], List[ChatMessage]], None]] = None,
        on_chat_message: Optional[Callable[[ChatMessage], None]] = None,
        on_unread_notification: Optional[Callable[[str, str, int, str], None]] = None,
        on_system_notice: Optional[Callable[[str], None]] = None,
        on_file_progress: Optional[Callable] = None,
    ) -> None:
        """Khởi tạo bộ điều khiển giả lập gắn các module logic thật với hàm gửi mạng ảo để kiểm thử UI."""
        self.my_name = my_name
        self.on_file_progress = on_file_progress

        # 1. Khởi tạo các module logic của Mạnh
        self.peer_tracker = PeerTracker(
            timeout=10.0,
            on_peers_updated=on_peers_updated,
        )
        self.message_store = MessageStore()
        self.unread_tracker = UnreadTracker()

        # 2. Khởi tạo SessionManager
        self.session_manager = SessionManager(
            my_name=self.my_name,
            peer_tracker=self.peer_tracker,
            message_store=self.message_store,
            unread_tracker=self.unread_tracker,
            send_network_message_func=self._mock_send_network,
            on_partner_changed=on_partner_changed,
            on_chat_message=on_chat_message,
            on_unread_notification=on_unread_notification,
            on_system_notice=on_system_notice,
        )

        self._running = False

    def start(self) -> None:
        """Kích hoạt chế độ giả lập: Tải 3 bạn ảo vào danh bạ."""
        self._running = True
        self.peer_tracker.start()

        # Nạp 3 bạn ảo mẫu theo đúng đề bài
        self.peer_tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
        self.peer_tracker.add_or_update_peer("Lan", "127.0.0.1", 5003, "away")
        self.peer_tracker.add_or_update_peer("Huy", "127.0.0.1", 5004, "online")

        # Luồng ngầm làm mới last_seen mỗi 3s để 3 bạn ảo không bị timeout sau 10s
        def keep_alive_loop():
            while self._running:
                time.sleep(3.0)
                if not self._running:
                    break
                self.peer_tracker.add_or_update_peer("Minh", "127.0.0.1", 5002, "online")
                self.peer_tracker.add_or_update_peer("Lan", "127.0.0.1", 5003, "away")
                self.peer_tracker.add_or_update_peer("Huy", "127.0.0.1", 5004, "online")

        threading.Thread(target=keep_alive_loop, name="MockKeepAliveThread", daemon=True).start()

    def stop(self) -> None:
        """Dừng chế độ giả lập."""
        self._running = False
        self.peer_tracker.stop()

    def _mock_send_network(self, partner: Peer, text: str) -> bool:
        """
        Giả lập việc gửi qua mạng: Hẹn giờ 1.2s sau bạn ảo sẽ tự động nhắn tin trả lời!
        """
        def auto_reply():
            """Chờ 1.2 giây rồi tự động phát sinh tin nhắn trả lời mẫu từ bạn ảo gửi về SessionManager."""
            time.sleep(1.2)
            if not self._running:
                return
            reply_text = random.choice(self.MOCK_RESPONSES)
            self.session_manager.on_message_received(
                sender_peer_id=partner.peer_id,
                sender_name=partner.name,
                text=reply_text,
            )

        threading.Thread(target=auto_reply, daemon=True).start()
        return True

    def simulate_mock_file_send(self, filepath: str) -> None:
        """
        Giả lập tiến trình gửi file (cập nhật thanh tiến trình 0% ... 100%) để test UI.
        """
        current_partner = self.session_manager.current_partner
        if not current_partner:
            if self.session_manager.on_system_notice:
                self.session_manager.on_system_notice("[THÔNG BÁO] Bạn chưa chọn người để gửi file.")
            return

        filename = os.path.basename(filepath)
        ext = os.path.splitext(filename)[1].lower()
        msg_type = "gif" if ext == ".gif" else ("image" if ext in {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".ico"} else ("video" if ext in {".mp4", ".avi", ".mov", ".mkv", ".webm", ".wmv", ".m4v"} else "file"))
        real_size = os.path.getsize(filepath) if os.path.isfile(filepath) else 10 * 1024 * 1024
        if hasattr(self.session_manager, "add_outgoing_file"):
            self.session_manager.add_outgoing_file(filepath, file_size=real_size, msg_type=msg_type)

        def file_worker():
            """Luồng nền mô phỏng gửi file 10MB theo 10 nấc tiến độ (10%..100%) rồi phản hồi xác nhận đã nhận."""
            total_size = 10 * 1024 * 1024  # Giả lập 10MB
            steps = 10
            for i in range(1, steps + 1):
                time.sleep(0.2)
                pct = int(i * 100 / steps)
                curr = int(total_size * pct / 100)
                if self.on_file_progress:
                    try:
                        self.on_file_progress(
                            direction="tx",
                            filename=filename,
                            total_bytes=total_size,
                            current_bytes=curr,
                            pct=pct,
                            done=(pct == 100),
                        )
                    except Exception as e:
                        print(f"[MockController] Lỗi progress: {e}")

            # Sau khi gửi file xong, bạn ảo cảm ơn
            time.sleep(0.5)
            self.session_manager.on_message_received(
                sender_peer_id=current_partner.peer_id,
                sender_name=current_partner.name,
                text=f"Đã nhận file '{filename}' thành công rồi nhé!",
            )

        threading.Thread(target=file_worker, daemon=True).start()

    def simulate_incoming_third_party_message(self) -> None:
        """
        Giả lập tình huống người thứ 3 (không phải người đang chat) gửi tin nhắn tới
        để kiểm tra xem chuông báo unread và bộ đếm có hoạt động đúng không.
        """
        # Chọn một người khác với current_partner
        curr_id = self.session_manager.current_partner_id
        peers = self.peer_tracker.get_online_peers()
        other_peers = [p for p in peers if p.peer_id != curr_id]

        if other_peers:
            target = random.choice(other_peers)
            self.session_manager.on_message_received(
                sender_peer_id=target.peer_id,
                sender_name=target.name,
                text="Alo bạn ơi, có tin nhắn mới cho bạn nè!",
            )


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module mock_testing/mock_controller.py")
#     print("=" * 60)
# 
#     def on_ui_peers(peers):
#         print(f"[Danh ba Online] {', '.join([p.name for p in peers])}")
# 
#     def on_ui_msg(msg):
#         print(f"[Khung Chat] {msg.format_line()}")
# 
#     def on_ui_unread(name, pid, count, preview):
#         print(f"[Thong bao] Co tin nhan tu {name} ({count} unread): {preview}")
# 
#     def on_ui_progress(direction, filename, total_bytes, current_bytes, pct, done):
#         print(f"[Tien trinh {pct}%] Da gui {filename}")
# 
#     mock = MockController(
#         my_name="Manh",
#         on_peers_updated=on_ui_peers,
#         on_chat_message=on_ui_msg,
#         on_unread_notification=on_ui_unread,
#         on_file_progress=on_ui_progress,
#     )
#     mock.start()
# 
#     print("\n--- 1. Manh bat dau chat voi Minh ---")
#     mock.session_manager.start_chat_with("Minh")
# 
#     print("\n--- 2. Manh nhan tin cho Minh ---")
#     mock.session_manager.send_chat_message("Chao ban Minh!")
#     print("Doi Minh tu dong phan hoi...")
#     time.sleep(2.0)
# 
#     print("\n--- 3. Gia lap Lan gui tin nhan toi (nguoi thu 3) ---")
#     mock.simulate_incoming_third_party_message()
# 
#     print("\n--- 4. Gia lap gui file ---")
#     mock.simulate_mock_file_send("do_an_mmt.pdf")
#     time.sleep(3.0)
# 
#     mock.stop()
#     print("\n[THANH CONG] MockController da san sang su dung.")
