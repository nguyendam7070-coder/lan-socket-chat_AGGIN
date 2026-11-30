# peer_discovery/peer_tracker.py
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
        """Khởi tạo PeerTracker."""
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
        """Được gọi mỗi khi nhận được bản tin UDP: HELLO|<name>|<tcp_port>|<status>."""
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
        """Xóa thủ công một peer khỏi danh sách (ví dụ khi nhận gói BYE)."""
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
        """Trả về bản sao danh sách tất cả các Peer đang trực tuyến."""
        with self._lock:
            peers_list = list(self._peers.values())
        peers_list.sort(key=lambda p: (p.name.lower(), p.peer_id))
        return peers_list

    def get_peer_by_id(self, peer_id: str) -> Optional[Peer]:
        """Tìm Peer theo chuỗi định danh duy nhất (VD: '192.168.1.15:49152')."""
        with self._lock:
            return self._peers.get(peer_id)

    def get_peer_by_name_or_index(self, identifier: str) -> Optional[Peer]:
        """Hỗ trợ người dùng chọn bạn để chat:"""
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
        """Vòng lặp chạy nền mỗi giây để tìm và xóa các Peer đã im lặng quá PEER_TIMEOUT (10s)."""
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
