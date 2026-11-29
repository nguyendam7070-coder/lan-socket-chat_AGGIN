"""
Module: ui_gui/theme_manager.py
Mục đích: Quản lý hệ thống Theme giao diện, hỗ trợ hiệu ứng loang màu (Gradient với Pillow),
bong bóng chat Messenger/Zalo, import file JSON tùy biến và lưu cấu hình độc lập.
"""

import json
import os
import sys
from typing import Any, Callable, Dict, List, Optional
import customtkinter
from PIL import Image, ImageDraw

PRESET_THEMES: Dict[str, Dict[str, Any]] = {
    "Trắng": {
        "name": "Trắng",
        "appearance_mode": "light",
        "window_bg": "#ffffff",
        "gradient_start": "#ffffff",
        "gradient_end": "#f8fafc",
        "sidebar_bg": "#ffffff",
        "card_bg": "#f8fafc",
        "textbox_bg": "#f1f5f9",
        "chat_gradient_start": "#f1f5f9",
        "chat_gradient_end": "#e2e8f0",
        "input_bg": "#ffffff",
        "input_border": "#cbd5e1",
        "primary_btn": "#0084ff",
        "primary_btn_hover": "#006bcf",
        "secondary_btn": "#e2e8f0",
        "secondary_btn_hover": "#cbd5e1",
        "active_peer": "#e0f2fe",
        "active_peer_hover": "#bae6fd",
        "normal_peer": "#f1f5f9",
        "normal_peer_hover": "#f1f5f9",
        "text_main": "#0f172a",
        "text_muted": "#64748b",
        "me_bubble_bg": "#0084ff",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#dbeafe",
        "partner_bubble_bg": "#ffffff",
        "partner_bubble_text": "#0f172a",
        "partner_bubble_name": "#0284c7",
        "partner_bubble_time": "#64748b",
        "system_badge_bg": "#e2e8f0",
        "system_badge_text": "#334155",
        "progress_fill": "#0084ff"
    },
    "Đen": {
        "name": "Đen",
        "appearance_mode": "dark",
        "window_bg": "#0f172a",
        "gradient_start": "#0f172a",
        "gradient_end": "#162032",
        "sidebar_bg": "#0f172a",
        "card_bg": "#1e293b",
        "textbox_bg": "#162032",
        "chat_gradient_start": "#162032",
        "chat_gradient_end": "#0f172a",
        "input_bg": "#0f172a",
        "input_border": "#334155",
        "primary_btn": "#0084ff",
        "primary_btn_hover": "#006bcf",
        "secondary_btn": "#334155",
        "secondary_btn_hover": "#475569",
        "active_peer": "#1e3a5f",
        "active_peer_hover": "#254a78",
        "normal_peer": "#1e293b",
        "normal_peer_hover": "#1e293b",
        "text_main": "#f8fafc",
        "text_muted": "#94a3b8",
        "me_bubble_bg": "#0084ff",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#dbeafe",
        "partner_bubble_bg": "#273549",
        "partner_bubble_text": "#f1f5f9",
        "partner_bubble_name": "#38bdf8",
        "partner_bubble_time": "#94a3b8",
        "system_badge_bg": "#1e293b",
        "system_badge_text": "#cbd5e1",
        "progress_fill": "#0084ff"
    }
}


def hex_to_rgb(hex_str: str) -> tuple:
    """Chuyển chuỗi mã màu hex sang tuple RGB."""
    hex_str = hex_str.lstrip("#")
    if len(hex_str) == 3:
        hex_str = "".join([c * 2 for c in hex_str])
    return tuple(int(hex_str[i:i + 2], 16) for i in (0, 2, 4))


def create_gradient_image(width: int, height: int, start_hex: str, end_hex: str) -> Image.Image:
    """Tạo ảnh PIL chuyển sắc mượt mà (Linear Gradient) theo chiều dọc/chéo."""
    w = max(width, 2)
    h = max(height, 2)
    r1, g1, b1 = hex_to_rgb(start_hex)
    r2, g2, b2 = hex_to_rgb(end_hex)

    img = Image.new("RGB", (2, h), color=0)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        draw.line([(0, y), (1, y)], fill=(r, g, b))

    return img.resize((w, h), Image.Resampling.BILINEAR)


class ThemeManager:
    """
    Quản lý tập trung các Theme trong ứng dụng GUI (hoàn toàn khép kín nội bộ trong ui_gui).
    """

    def __init__(self, config_dir: Optional[str] = None) -> None:
        """Khởi tạo bộ quản lý theme, nạp cấu hình từ `settings.json` và áp dụng chế độ sáng/tối ban đầu."""
        if config_dir is None:
            if getattr(sys, "frozen", False):
                config_dir = os.path.dirname(os.path.abspath(sys.executable))
            else:
                config_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_file = os.path.join(config_dir, "settings.json")

        self.themes: Dict[str, Dict[str, Any]] = dict(PRESET_THEMES)
        self.current_theme_name: str = "Trắng"
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []

        self.load_settings()
        try:
            customtkinter.set_appearance_mode(self.get_theme().get("appearance_mode", "light"))
        except Exception:
            pass

    def load_settings(self) -> None:
        """Đọc file settings.json nếu tồn tại."""
        if not os.path.exists(self.config_file):
            return
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                saved_theme = data.get("current_theme", "Trắng")
                if saved_theme in self.themes:
                    self.current_theme_name = saved_theme
                    customtkinter.set_appearance_mode(self.get_theme().get("appearance_mode", "light"))
        except Exception:
            pass

    def save_settings(self) -> None:
        """Lưu cấu hình và các theme tự định nghĩa vào settings.json."""
        custom_themes = {
            k: v for k, v in self.themes.items() if k not in PRESET_THEMES
        }
        data = {
            "current_theme": self.current_theme_name,
            "custom_themes": custom_themes
        }
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def import_theme_from_file(self, file_path: str) -> Optional[str]:
        """
        Nạp file JSON chứa cấu hình theme tự định nghĩa.
        Trả về tên Theme nếu thành công, None nếu thất bại.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                theme_data = json.load(f)

            theme_name = theme_data.get("name", "").strip()
            if not theme_name:
                theme_name = os.path.splitext(os.path.basename(file_path))[0]
                theme_data["name"] = theme_name

            base = dict(PRESET_THEMES["Đen"])
            base.update(theme_data)
            self.themes[theme_name] = base
            self.save_settings()
            return theme_name
        except Exception:
            return None

    def get_theme(self, name: Optional[str] = None) -> Dict[str, Any]:
        """Lấy bảng màu của theme hiện tại hoặc theme được chỉ định."""
        target = name if name is not None else self.current_theme_name
        return self.themes.get(target, PRESET_THEMES["Trắng"])

    def get_available_theme_names(self) -> List[str]:
        """Lấy danh sách tất cả tên theme khả dụng."""
        return list(self.themes.keys())

    def set_theme(self, name: str) -> bool:
        """Kích hoạt và áp dụng theme mới."""
        if name not in self.themes:
            return False

        self.current_theme_name = name
        theme = self.get_theme(name)

        mode = theme.get("appearance_mode", "dark")
        try:
            customtkinter.set_appearance_mode(mode)
        except Exception:
            pass

        self.save_settings()
        self.notify_listeners()
        return True

    def register_listener(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Đăng ký hàm lắng nghe khi đổi theme."""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def notify_listeners(self) -> None:
        """Thông báo cho tất cả các widget đã đăng ký cập nhật giao diện."""
        theme = self.get_theme()
        for callback in self._listeners:
            try:
                callback(theme)
            except Exception:
                pass
