"""
Module: peer_discovery/peer_tracker.py
Mục đích: Quản lý danh bạ trực tuyến (Online list) và tự động xóa peer hết hạn (10s).

Thư viện cần dùng (Imports):
- `time`, `threading`, `logging`, `typing`, `core_common.models`, `core_common.constants`

Tên Hàm / Tên Lớp & Quy ước Tham số chuẩn:
Class `PeerTracker`:
• `register_or_update_peer(name, ip, tcp_port, status) -> Tuple[Peer, bool]`
  - Tiếp nhận gói HELLO; cập nhật touch() nếu đã có, tạo mới nếu chưa.
• `remove_peer(peer_id: str) -> Optional[Peer]`
  - Xóa peer khỏi danh bạ khi nhận BYE hoặc ngắt kết nối.
• `get_peer(peer_id: str) -> Optional[Peer]`
  - Lấy đối tượng Peer theo peer_id ("ip:port").
• `get_online_peers() -> List[Peer]`
  - Trả về danh sách các bạn bè hiện đang online còn hiệu lực.
• `start_expiry_sweeper(on_peers_updated, on_peer_offline, timeout=10.0, interval=1.0) -> Tuple[threading.Thread, threading.Event]`
  - Khởi chạy luồng định kỳ mỗi 1.0s quét và lọc bỏ peer quá 10s im lặng.
• `stop_expiry_sweeper(stop_event: threading.Event) -> None`
  - Dừng luồng quét hết hạn danh bạ an toàn.
"""

import time
import threading
import sys
import os
from typing import Dict, List, Optional, Callable

# Đảm bảo import được khi chạy trực tiếp file từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.constants import PEER_TIMEOUT
from core_common.models import Peer


class PeerTracker:
    """
    Quản lý danh bạ các Peer đang trực tuyến trên mạng LAN.
    Tự động đồng bộ bằng threading.RLock để bảo đảm an toàn đa luồng.
    """

    def __init__(
        self,
        timeout: float = PEER_TIMEOUT,
        on_peers_updated: Optional[Callable[[List[Peer]], None]] = None,
        on_peer_offline: Optional[Callable[[Peer], None]] = None,
    ) -> None:
        """
        Khởi tạo PeerTracker.
        :param timeout: Thời gian (giây) không nhận được HELLO thì coi là offline (mặc định 10.0s).
        :param on_peers_updated: Hàm callback được gọi khi danh sách online có sự thay đổi.
        :param on_peer_offline: Hàm callback được gọi khi có một peer bị xóa do timeout.
        """
        self.timeout: float = timeout
        self.on_peers_updated: Optional[Callable[[List[Peer]], None]] = on_peers_updated
        self.on_peer_offline: Optional[Callable[[Peer], None]] = on_peer_offline

        # Khóa đồng bộ an toàn đa luồng
        self._lock = threading.RLock()

        # Từ điển lưu các Peer theo peer_id ("ip:tcp_port")
        self._peers: Dict[str, Peer] = {}

        # Luồng ngầm quét định kỳ (timeout cleaner)
        self._running: bool = False
        self._cleaner_thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Khởi động luồng ngầm tự động quét và gỡ bỏ peer hết hạn."""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._cleaner_thread = threading.Thread(
                target=self._timeout_cleaner_loop,
                name="PeerTimeoutCleanerThread",
                daemon=True,
            )
            self._cleaner_thread.start()

    def stop(self) -> None:
        """Dừng luồng quét ngầm khi thoát chương trình."""
        with self._lock:
            self._running = False
        if self._cleaner_thread and self._cleaner_thread.is_alive():
            self._cleaner_thread.join(timeout=1.0)

    def add_or_update_peer(
        self, name: str, ip: str, tcp_port: int, status: str = "online"
    ) -> bool:
        """
        Được gọi mỗi khi nhận được bản tin UDP: HELLO|<name>|<tcp_port>|<status>.
        Nếu bạn mới: thêm vào danh sách.
        Nếu bạn cũ: cập nhật thời gian last_seen và trạng thái.
        :return: True nếu có bạn mới hoặc trạng thái thay đổi; False nếu chỉ làm mới last_seen.
        """
        peer_id = f"{ip}:{tcp_port}"
        state_changed = False

        with self._lock:
            if peer_id in self._peers:
                peer = self._peers[peer_id]
                # Kiểm tra xem có đổi tên hoặc đổi trạng thái online/away không
                if peer.name != name or peer.status != status:
                    state_changed = True
                peer.touch(name, status)
            else:
                # Thêm bạn mới vào danh bạ
                new_peer = Peer(
                    name=name, ip=ip, tcp_port=tcp_port, status=status
                )
                self._peers[peer_id] = new_peer
                state_changed = True

            peers_snapshot = self.get_online_peers()

        # Kích hoạt callback ngoài phạm vi lock để tránh deadlock
        if state_changed and self.on_peers_updated:
            try:
                self.on_peers_updated(peers_snapshot)
            except Exception as e:
                print(f"[PeerTracker] Lỗi khi gọi on_peers_updated: {e}")

        return state_changed

    def remove_peer(self, peer_id: str) -> Optional[Peer]:
        """
        Xóa thủ công một peer khỏi danh sách (ví dụ khi nhận gói BYE).
        """
        removed_peer = None
        with self._lock:
            if peer_id in self._peers:
                removed_peer = self._peers.pop(peer_id)
                peers_snapshot = self.get_online_peers()
            else:
                return None

        if self.on_peer_offline:
            try:
                self.on_peer_offline(removed_peer)
            except Exception as e:
                print(f"[PeerTracker] Lỗi khi gọi on_peer_offline: {e}")

        if self.on_peers_updated:
            try:
                self.on_peers_updated(peers_snapshot)
            except Exception as e:
                print(f"[PeerTracker] Lỗi khi gọi on_peers_updated: {e}")

        return removed_peer

    def get_online_peers(self) -> List[Peer]:
        """
        Trả về bản sao danh sách tất cả các Peer đang trực tuyến.
        Danh sách được sắp xếp theo tên để hiển thị ổn định trên giao diện.
        """
        with self._lock:
            peers_list = list(self._peers.values())
        peers_list.sort(key=lambda p: (p.name.lower(), p.peer_id))
        return peers_list

    def get_peer_by_id(self, peer_id: str) -> Optional[Peer]:
        """Tìm Peer theo chuỗi định danh duy nhất (VD: '192.168.1.15:5001')."""
        with self._lock:
            return self._peers.get(peer_id)

    def get_peer_by_name_or_index(self, identifier: str) -> Optional[Peer]:
        """
        Hỗ trợ người dùng chọn bạn để chat:
        - Có thể truyền số thứ tự 1, 2, 3... (theo danh sách /list)
        - Hoặc truyền tên (không phân biệt hoa/thường)
        - Hoặc truyền trực tiếp chuỗi 'ip:port'
        """
        if not identifier:
            return None
        clean_id = identifier.strip()
        if not clean_id:
            return None
        peers = self.get_online_peers()

        # 1. Thử tìm theo số thứ tự (1-based index)
        if clean_id.isdigit():
            idx = int(clean_id) - 1
            if 0 <= idx < len(peers):
                return peers[idx]

        # 2. Thử tìm theo peer_id chính xác
        for p in peers:
            if p.peer_id == clean_id:
                return p

        # 3. Thử tìm theo tên người dùng
        for p in peers:
            if p.name.lower() == clean_id.lower():
                return p

        return None

    def _timeout_cleaner_loop(self) -> None:
        """
        Vòng lặp chạy nền mỗi giây để tìm và xóa các Peer đã im lặng quá PEER_TIMEOUT (10s).
        """
        while self._running:
            time.sleep(1.0)
            if not self._running:
                break

            expired_peers: List[Peer] = []
            with self._lock:
                # Quét tìm những bạn quá 10s không gửi HELLO
                for peer_id, peer in list(self._peers.items()):
                    if peer.is_expired(self.timeout):
                        expired_peers.append(peer)
                        del self._peers[peer_id]

                peers_snapshot = self.get_online_peers()

            # Bắn sự kiện ra bên ngoài
            for peer in expired_peers:
                if self.on_peer_offline:
                    try:
                        self.on_peer_offline(peer)
                    except Exception as e:
                        print(f"[PeerTracker] Lỗi on_peer_offline cho {peer.name}: {e}")

            if expired_peers and self.on_peers_updated:
                try:
                    self.on_peers_updated(peers_snapshot)
                except Exception as e:
                    print(f"[PeerTracker] Lỗi on_peers_updated: {e}")


# =====================================================================
# KHỐI KIỂM THỬ ĐỘC LẬP CHO THÀNH VIÊN B (MẠNH TỰ CHẠY ĐỂ TEST)
# =====================================================================
# if __name__ == "__main__":
#     print("=" * 60)
#     print("[TEST] Module peer_discovery/peer_tracker.py")
#     print("=" * 60)
# 
#     # 1. Khởi tạo callbacks
#     def on_updated(peer_list: List[Peer]):
#         print(f"\n[CAP NHAT] Hien co {len(peer_list)} ban be dang Online:")
#         for idx, p in enumerate(peer_list, start=1):
#             print(f"   {idx}. {p.name} ({p.peer_id}) - Trang thai: {p.status}")
# 
#     def on_offline(peer: Peer):
#         print(f"\n[THONG BAO] Ban '{peer.name}' ({peer.peer_id}) da offline sau 10s.")
# 
#     # Thiết lập tracker với timeout rút ngắn còn 3s để test nhanh (thay vì đợi 10s)
#     tracker = PeerTracker(timeout=3.0, on_peers_updated=on_updated, on_peer_offline=on_offline)
#     tracker.start()
# 
#     try:
#         print("\n--- 1. Them 2 ban be vao he thong ---")
#         tracker.add_or_update_peer(name="Minh", ip="192.168.1.10", tcp_port=5001, status="online")
#         tracker.add_or_update_peer(name="Lan", ip="192.168.1.11", tcp_port=5002, status="away")
# 
#         print("\n--- 2. Thu tim kiem theo Ten hoac So thu tu ---")
#         p_by_name = tracker.get_peer_by_name_or_index("minh")
#         p_by_idx = tracker.get_peer_by_name_or_index("2")
#         print(f"Tim 'minh' -> {p_by_name.name} ({p_by_name.peer_id})")
#         print(f"Tim index '2' -> {p_by_idx.name} ({p_by_idx.peer_id})")
# 
#         print("\n--- 3. Thu nghiem Timeout (Lan ngung gui HELLO, Minh lien tuc giu ket noi) ---")
#         print("Dang doi 4 giay de xem Lan bi tu dong xoa...")
#         for i in range(4):
#             time.sleep(1)
#             # Minh liên tục gửi HELLO (touch)
#             tracker.add_or_update_peer(name="Minh", ip="192.168.1.10", tcp_port=5001, status="online")
#             print(f"   Giay thu {i+1}...")
# 
#         print("\n--- 4. Kiem tra danh sach sau khi Lan het han ---")
#         current_peers = tracker.get_online_peers()
#         print(f"So ban con lai: {len(current_peers)} (Ky vong: chi con Minh)")
#         assert len(current_peers) == 1 and current_peers[0].name == "Minh", "Test that bai!"
#         print("[THANH CONG] Kiem thu Timeout 10s va RLock hoat dong dung theo yeu cau.")
# 
#     finally:
#         tracker.stop()
