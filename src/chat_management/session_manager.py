# chat_management/session_manager.py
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
        """Xử lý lệnh /chat <name | index | peer_id> hoặc khi người dùng click vào danh sách GUI."""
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
        """Xử lý lệnh /leave: Rời khỏi phiên chat hiện tại và quay về màn hình chờ."""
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
        """Người dùng gửi tin nhắn văn bản từ bàn phím."""
        clean_text = text.strip()
        if not clean_text:
            return False

        with self._lock:
            if not self.current_partner:
                self._notify_system("[THÔNG BÁO] Bạn chưa chọn người để chat. Hãy gõ: /chat <tên hoặc STT>")
                return False

            partner = self.current_partner

        # Gửi dữ liệu qua socket TCP xuống Tầng Mạng TRƯỚC khi lưu/hiển thị dấu tick
        if self.send_network_message_func:
            try:
                success = self.send_network_message_func(partner, clean_text)
                if not success:
                    self._notify_system(f"[Lỗi] Không thể gửi tin nhắn tới {partner.name} (mất kết nối).")
                    return False
            except Exception as e:
                self._notify_system(f"[Lỗi] Lỗi mạng khi gửi tin: {e}")
                return False

        msg = ChatMessage(sender_name=self.my_name, text=clean_text, is_me=True)
        with self._lock:
            self.message_store.append_message(partner.peer_id, msg)

        # Chỉ hiển thị tin nhắn kèm dấu tick khi đã gửi thành công
        if self.on_chat_message:
            try:
                self.on_chat_message(msg)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_chat_message: {e}")

        return True

    def on_message_received(self, sender_peer_id: str, sender_name: str, text: str) -> None:
        """Được gọi bởi Tầng Mạng (TCP Receiver) mỗi khi có tin nhắn mới gửi đến."""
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
        """Ghi nhận file / phương tiện đã gửi vào lịch sử hội thoại và hiển thị lên khung chat."""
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
        """Tiếp nhận file / ảnh / gif / video từ luồng TCP, lưu lịch sử và hiển thị trực tiếp lên khung chat."""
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
        """Xử lý khi đối tác đang chat bị mất kết nối hoặc thoát đột ngột (Mục 5.3)."""
        with self._lock:
            if self.current_partner and self.current_partner.peer_id == peer_id:
                partner_name = self.current_partner.name
                self.current_partner = None
                if self.on_partner_changed:
                    try:
                        self.on_partner_changed(None, [])
                    except Exception as e:
                        print(f"[SessionManager] Lỗi on_partner_changed: {e}")
                self._notify_system(f"[THÔNG BÁO] Kết nối tới {partner_name} đã bị gián đoạn. Đã quay về màn hình chờ.")

    def _notify_system(self, msg: str) -> None:
        """Thông báo tin tức hệ thống lên giao diện người dùng."""
        if self.on_system_notice:
            try:
                self.on_system_notice(msg)
            except Exception as e:
                print(f"[SessionManager] Lỗi on_system_notice: {e}")
        else:
            print(f"[He thong] {msg}")

