"""
Module: chat_management/session_manager.py
Mục đích: Điều phối trạng thái phiên chat (đang mở chat với ai, chuyển đổi đối tác).

Thư viện cần dùng (Imports):
- `socket`, `threading`, `logging`, `typing`, `core_common.models`, `network_framing.protocol_packer`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `SessionManager`:
• `set_current_partner(partner: Optional[Peer]) -> None`
  - Thiết lập đối tác đang mở chat hiện tại, kích hoạt callback on_partner_changed.
• `get_current_partner() -> Optional[Peer]`
  - Lấy thông tin đối tác chat hiện tại.
• `start_chat_with(target_identifier: str, online_peers: List[Peer]) -> Optional[Peer]`
  - Mở chat với bạn bè theo tên, STT danh sách hoặc peer_id.
• `leave_current_chat() -> Optional[Peer]`
  - Rời khỏi phiên chat hiện tại và quay về sảnh chờ.
• `send_chat_message(sock: Optional[socket.socket], text: str) -> Optional[ChatMessage]`
  - Đóng gói tin nhắn văn bản, gửi qua socket và trả về ChatMessage để lưu lịch sử.
• `handle_incoming_message(peer_id: str, sender_name: str, text: str) -> ChatMessage`
  - Tiếp nhận tin nhắn gửi tới từ luồng TCP, đóng gói thành ChatMessage.
• `handle_peer_disconnected(peer_id: str) -> None`
  - Xử lý khi đối tác hiện tại bị ngắt kết nối hoặc gửi BYE.
"""

import sys
import os
import threading
from typing import Optional, List, Callable

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.emoji_text import format_unread_preview
from core_common.models import Peer, ChatMessage
from peer_discovery.peer_tracker import PeerTracker
from chat_management.message_store import MessageStore
from chat_management.unread_tracker import UnreadTracker


class SessionManager:
    """
    Bộ điều phối phiên chat trung tâm.
    Kết nối chặt chẽ giữa Danh bạ (PeerTracker), Lịch sử tin nhắn (MessageStore),
    Bộ đếm chưa đọc (UnreadTracker) và các giao diện người dùng (GUI/CLI).
    """

    def __init__(
        self,
        my_name: str = "Me",
        peer_tracker: Optional[PeerTracker] = None,
        message_store: Optional[MessageStore] = None,
        unread_tracker: Optional[UnreadTracker] = None,
        send_network_message_func: Optional[Callable[[Peer, str], bool]] = None,
        on_partner_changed: Optional[Callable[[Optional[Peer], List[ChatMessage]], None]] = None,
        on_chat_message: Optional[Callable[[ChatMessage], None]] = None,
        on_unread_notification: Optional[Callable[[str, str, int, str], None]] = None,
        on_system_notice: Optional[Callable[[str], None]] = None,
    ) -> None:
        """Khởi tạo bộ điều phối phiên chat liên kết PeerTracker, MessageStore, UnreadTracker, hàm gửi mạng và các callback UI."""
        self.my_name = my_name
        self.peer_tracker = peer_tracker or PeerTracker()
        self.message_store = message_store or MessageStore()
        self.unread_tracker = unread_tracker or UnreadTracker()

        # Hàm gửi gói tin mạng xuống Tầng Vận chuyển TCP (Khánh/Nguyên phụ trách)
        self.send_network_message_func = send_network_message_func

        # Các callback thông báo lên giao diện (UI)
        self.on_partner_changed = on_partner_changed
        self.on_chat_message = on_chat_message
        self.on_unread_notification = on_unread_notification
        self.on_system_notice = on_system_notice

        # Quản lý đối tác chat hiện tại (bảo vệ an toàn bằng Lock)
        self._lock = threading.RLock()
        self.current_partner: Optional[Peer] = None

    @property
    def current_partner_id(self) -> Optional[str]:
        """Trả về peer_id (`ip:port`) của đối tác đang chat hiện tại, hoặc None nếu chưa chọn ai."""
        with self._lock:
            return self.current_partner.peer_id if self.current_partner else None

    def start_chat_with(self, target: str) -> bool:
        """
        Xử lý lệnh /chat <name | index | peer_id> hoặc khi người dùng click vào danh sách GUI.
        :param target: Tên (VD: 'Minh'), số thứ tự (VD: '1') hoặc '192.168.1.10:5001'.
        :return: True nếu bắt đầu phiên thành công, False nếu không tìm thấy.
        """
        if not target or not target.strip():
            self._notify_system("[LỖI] Vui lòng nhập tên hoặc số thứ tự bạn bè: /chat <target>")
            return False

        peer = self.peer_tracker.get_peer_by_name_or_index(target)
        if not peer:
            self._notify_system(f"[LỖI] Không tìm thấy bạn bè phù hợp với từ khóa '{target}'. Dùng /list để xem danh sách.")
            return False

        with self._lock:
            self.current_partner = peer
            peer_id = peer.peer_id

            # Đặt lại số tin nhắn chưa đọc của người này về 0
            unread_cleared = self.unread_tracker.reset_unread(peer_id)

            # Lấy lịch sử trò chuyện đã có
            history = self.message_store.get_history(peer_id)

        if unread_cleared > 0:
            self._notify_system(f"[*] Switched to {peer.name} — {unread_cleared} unread messages marked as read.")
        else:
            self._notify_system(f"[*] Bắt đầu cuộc trò chuyện với {peer.name} ({peer_id}).")

        # Cập nhật UI
        if self.on_partner_changed:
            try:
                self.on_partner_changed(peer, history)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_partner_changed: {e}")

        return True

    def leave_current_chat(self) -> bool:
        """
        Xử lý lệnh /leave: Rời khỏi phiên chat hiện tại và quay về màn hình chờ.
        """
        with self._lock:
            if not self.current_partner:
                self._notify_system("[THÔNG BÁO] Bạn chưa ở trong phiên chat nào.")
                return False

            old_partner_name = self.current_partner.name
            self.current_partner = None

        self._notify_system(f"[*] Đã rời khỏi cuộc trò chuyện với {old_partner_name}. Quay về màn hình chờ.")

        if self.on_partner_changed:
            try:
                self.on_partner_changed(None, [])
            except Exception as e:
                print(f"[SessionManager] Lỗi on_partner_changed: {e}")

        return True

    def send_chat_message(self, text: str) -> bool:
        """
        Người dùng gửi tin nhắn văn bản từ bàn phím.
        """
        clean_text = text.strip()
        if not clean_text:
            return False

        with self._lock:
            if not self.current_partner:
                self._notify_system("[THÔNG BÁO] Bạn chưa chọn người để chat. Hãy gõ: /chat <tên hoặc STT>")
                return False

            partner = self.current_partner
            msg = ChatMessage(sender_name=self.my_name, text=clean_text, is_me=True)
            self.message_store.append_message(partner.peer_id, msg)

        # Hiển thị tin nhắn của chính mình lên UI
        if self.on_chat_message:
            try:
                self.on_chat_message(msg)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_chat_message: {e}")

        # Gửi dữ liệu qua socket TCP xuống Tầng Mạng
        if self.send_network_message_func:
            try:
                success = self.send_network_message_func(partner, clean_text)
                if not success:
                    self._notify_system(f"[LỖI] Không thể gửi tin nhắn tới {partner.name}. Vui lòng thử lại.")
                    return False
            except Exception as e:
                self._notify_system(f"[LỖI] Lỗi mạng khi gửi tin: {e}")
                return False

        return True

    def on_message_received(self, sender_peer_id: str, sender_name: str, text: str) -> None:
        """
        Được gọi bởi Tầng Mạng (TCP Receiver) mỗi khi có tin nhắn mới gửi đến.
        """
        msg = ChatMessage(sender_name=sender_name, text=text, is_me=False)

        with self._lock:
            # 1. Luôn lưu vào lịch sử
            self.message_store.append_message(sender_peer_id, msg)
            is_active_chat = (
                self.current_partner is not None and self.current_partner.peer_id == sender_peer_id
            )

        if is_active_chat:
            # Nếu đang mở phòng chat với người này -> Hiển thị trực tiếp lên khung chat
            if self.on_chat_message:
                try:
                    self.on_chat_message(msg)
                except Exception as e:
                    print(f"[SessionManager] Lỗi on_chat_message: {e}")
        else:
            # Nếu người thứ ba nhắn tới -> Tăng bộ đếm unread và phát chuông thông báo
            count = self.unread_tracker.increment_unread(sender_peer_id)
            preview = format_unread_preview(text)
            if self.on_unread_notification:
                try:
                    self.on_unread_notification(sender_name, sender_peer_id, count, preview)
                except Exception as e:
                    print(f"[SessionManager] Lỗi on_unread_notification: {e}")
            else:
                self._notify_system(f"[*] Tin nhắn mới từ {sender_name} ({count} chưa đọc): {preview}")

    def add_outgoing_file(
        self,
        file_path: str,
        file_size: int = 0,
        msg_type: str = "file",
    ) -> Optional[ChatMessage]:
        """
        Ghi nhận file / phương tiện đã gửi vào lịch sử hội thoại và hiển thị lên khung chat.
        """
        filename = os.path.basename(file_path)
        with self._lock:
            if not self.current_partner:
                return None
            partner = self.current_partner
            msg = ChatMessage(
                sender_name=self.my_name,
                text=filename,
                is_me=True,
                msg_type=msg_type,
                file_path=file_path,
                file_size=file_size,
            )
            self.message_store.append_message(partner.peer_id, msg)

        if self.on_chat_message:
            try:
                self.on_chat_message(msg)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_chat_message: {e}")

        return msg

    def on_file_received(
        self,
        sender_peer_id: str,
        sender_name: str,
        file_path: str,
        file_size: int = 0,
        msg_type: str = "file",
    ) -> None:
        """
        Tiếp nhận file / ảnh / gif / video từ luồng TCP, lưu lịch sử và hiển thị trực tiếp lên khung chat.
        """
        filename = os.path.basename(file_path)
        msg = ChatMessage(
            sender_name=sender_name,
            text=filename,
            is_me=False,
            msg_type=msg_type,
            file_path=file_path,
            file_size=file_size,
        )

        with self._lock:
            self.message_store.append_message(sender_peer_id, msg)
            is_active_chat = (
                self.current_partner is not None and self.current_partner.peer_id == sender_peer_id
            )

        if is_active_chat:
            if self.on_chat_message:
                try:
                    self.on_chat_message(msg)
                except Exception as e:
                    print(f"[SessionManager] Lỗi on_chat_message: {e}")
        else:
            count = self.unread_tracker.increment_unread(sender_peer_id)
            preview = f"[{msg_type.upper()}] {filename}"
            if self.on_unread_notification:
                try:
                    self.on_unread_notification(sender_name, sender_peer_id, count, preview)
                except Exception as e:
                    print(f"[SessionManager] Lỗi on_unread_notification: {e}")
            else:
                self._notify_system(f"[*] {sender_name} đã gửi {filename} ({count} unread)")

    def handle_peer_disconnected(self, peer_id: str) -> None:
        """
        Xử lý khi đối tác đang chat bị mất kết nối hoặc thoát đột ngột (Mục 5.3).
        """
        with self._lock:
            if self.current_partner and self.current_partner.peer_id == peer_id:
                partner_name = self.current_partner.name
                self.current_partner = None
                self._notify_system(f"[THÔNG BÁO] Kết nối tới {partner_name} đã bị gián đoạn. Đã quay về màn hình chờ.")
                if self.on_partner_changed:
                    try:
                        self.on_partner_changed(None, [])
                    except Exception as e:
                        print(f"[SessionManager] Lỗi on_partner_changed: {e}")

    def _notify_system(self, msg: str) -> None:
        """Thông báo tin tức hệ thống lên giao diện người dùng."""
        if self.on_system_notice:
            try:
                self.on_system_notice(msg)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_system_notice: {e}")
        else:
            print(f"[He thong] {msg}")


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module chat_management/session_manager.py")
#     print("=" * 60)
# 
#     # Giả lập tracker có sẵn 2 bạn bè
#     tracker = PeerTracker()
#     tracker.add_or_update_peer("Minh", "192.168.1.10", 5001, "online")
#     tracker.add_or_update_peer("Lan", "192.168.1.11", 5002, "online")
# 
#     def mock_send_net(partner: Peer, text: str) -> bool:
#         print(f"   [Gui Socket gia lap] Gui toi {partner.peer_id}: {text}")
#         return True
# 
#     def on_partner_ui(partner: Optional[Peer], history: List[ChatMessage]):
#         name = partner.name if partner else "None (Man hinh cho)"
#         print(f"\n[UI Event] Chuyen doi tac sang: {name} (Lich su: {len(history)} tin nhan)")
# 
#     def on_chat_msg_ui(msg: ChatMessage):
#         print(f"[UI Chat View] {msg.format_line()}")
# 
#     def on_unread_ui(name: str, pid: str, count: int, preview: str):
#         print(f"[UI Thong Bao] [*] New message from {name} ({count} unread): {preview}")
# 
#     def on_sys_ui(notice: str):
#         print(f"[UI Notice] {notice}")
# 
#     session = SessionManager(
#         my_name="Manh",
#         peer_tracker=tracker,
#         send_network_message_func=mock_send_net,
#         on_partner_changed=on_partner_ui,
#         on_chat_message=on_chat_msg_ui,
#         on_unread_notification=on_unread_ui,
#         on_system_notice=on_sys_ui,
#     )
# 
#     print("\n--- 1. Manh mo chat voi Minh ---")
#     session.start_chat_with("Minh")
#     session.send_chat_message("Chao Minh nhe, minh la Manh!")
# 
#     print("\n--- 2. Minh gui tin nhan tra loi (dang trong active chat) ---")
#     session.on_message_received("192.168.1.10:5001", "Minh", "Chao Manh, minh nghe ro!")
# 
#     print("\n--- 3. Lan nhan tin toi luc Manh dang chat voi Minh (nguoi thu 3) ---")
#     session.on_message_received("192.168.1.11:5002", "Lan", "Manh oi mai co hoc mon MMT khong?")
#     session.on_message_received("192.168.1.11:5002", "Lan", "Nhan lai cho minh nhe!")
# 
#     print("\n--- 4. Manh chuyen sang chat voi Lan (/chat Lan) ---")
#     session.start_chat_with("Lan")
# 
#     print("\n--- 5. Manh roi phong chat (/leave) ---")
#     session.leave_current_chat()
# 
#     print("\n[THANH CONG] SessionManager dieu phoi dung cac ca nghiep vu.")
