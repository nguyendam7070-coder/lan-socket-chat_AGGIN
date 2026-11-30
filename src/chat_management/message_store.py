# chat_management/message_store.py
# message_store.py
import json
import sys
import os
import threading
from typing import Dict, List, Optional

# Đảm bảo import được khi chạy trực tiếp từ thư mục con
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core_common.models import ChatMessage


class MessageStore:
    """
    Quản lý bộ nhớ lưu trữ lịch sử tin nhắn trò chuyện giữa người dùng và các đối tác.
    Sử dụng threading.RLock để bảo đảm an toàn tuyệt đối trong môi trường đa luồng
    (khi các luồng TCP Receiver cùng lúc nhận tin nhắn từ nhiều bạn bè khác nhau).
    Hỗ trợ tùy chọn lưu bền vững ra file JSON trên đĩa (`storage_path`).
    """

    def __init__(self, storage_path: Optional[str] = None) -> None:
        """Khởi tạo kho lưu lịch sử tin nhắn (bảo vệ bằng RLock) và nạp lại dữ liệu cũ từ đĩa nếu có storage_path."""
        self._lock = threading.RLock()
        self.storage_path: Optional[str] = storage_path
        # Cấu trúc: {peer_id: [ChatMessage, ChatMessage, ...]}
        self._histories: Dict[str, List[ChatMessage]] = {}
        if self.storage_path:
            self._load_from_disk()

    def _load_from_disk(self) -> None:
        """Đọc file JSON tại storage_path và khôi phục danh sách ChatMessage theo từng peer_id vào bộ nhớ."""
        if not self.storage_path or not os.path.isfile(self.storage_path):
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return
            loaded: Dict[str, List[ChatMessage]] = {}
            for peer_id, items in data.items():
                if not isinstance(items, list):
                    continue
                msgs: List[ChatMessage] = []
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    msgs.append(
                        ChatMessage(
                            sender_name=str(item.get("sender_name", "")),
                            text=str(item.get("text", "")),
                            is_me=bool(item.get("is_me", False)),
                            timestamp=item.get("timestamp"),
                            msg_type=str(item.get("msg_type", "text")),
                            file_path=item.get("file_path"),
                            file_size=int(item.get("file_size", 0) or 0),
                        )
                    )
                loaded[str(peer_id)] = msgs
            with self._lock:
                self._histories = loaded
        except Exception as e:
            print(f"[MessageStore] Không thể nạp lịch sử chat từ '{self.storage_path}': {e}")

    def _save_to_disk(self) -> None:
        """Tuần tự hóa lịch sử chat sang JSON, ghi qua file tạm .tmp rồi os.replace để lưu an toàn xuống đĩa."""
        if not self.storage_path:
            return
        try:
            parent = os.path.dirname(os.path.abspath(self.storage_path))
            if parent:
                os.makedirs(parent, exist_ok=True)
            serializable = {
                pid: [
                    {
                        "sender_name": m.sender_name,
                        "text": m.text,
                        "is_me": m.is_me,
                        "timestamp": m.timestamp,
                        "msg_type": getattr(m, "msg_type", "text"),
                        "file_path": getattr(m, "file_path", None),
                        "file_size": int(getattr(m, "file_size", 0) or 0),
                    }
                    for m in msgs
                ]
                for pid, msgs in self._histories.items()
            }
            tmp_path = f"{self.storage_path}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(serializable, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, self.storage_path)
        except Exception as e:
            print(f"[MessageStore] Không thể lưu lịch sử chat vào '{self.storage_path}': {e}")

    def append_message(self, peer_id: str, message: ChatMessage) -> None:
        """Lưu một tin nhắn mới vào lịch sử hội thoại với một peer."""
        with self._lock:
            if peer_id not in self._histories:
                self._histories[peer_id] = []
            self._histories[peer_id].append(message)
            self._save_to_disk()

    def get_history(self, peer_id: str) -> List[ChatMessage]:
        """Lấy toàn bộ danh sách lịch sử tin nhắn đã trao đổi với peer."""
        with self._lock:
            return list(self._histories.get(peer_id, []))

    def clear_history(self, peer_id: str) -> None:
        """Xóa sạch lịch sử tin nhắn với một peer (ví dụ khi rời phòng hoặc dọn dẹp)."""
        with self._lock:
            if peer_id in self._histories:
                self._histories[peer_id].clear()
                self._save_to_disk()

    def get_all_peer_ids(self) -> List[str]:
        """Lấy danh sách tất cả các peer_id đã từng phát sinh tin nhắn."""
        with self._lock:
            return list(self._histories.keys())
