"""
Module: ui_gui/theme_manager.py
Mục đích: Quản lý hệ thống Theme giao diện, hỗ trợ hiệu ứng loang màu (Gradient với Pillow),
bong bóng chat Messenger/Zalo, import file JSON tùy biến và lưu cấu hình độc lập.
"""

import json
import os
from typing import Any, Callable, Dict, List, Optional
import customtkinter
from PIL import Image, ImageDraw

PRESET_THEMES: Dict[str, Dict[str, Any]] = {
    "Dark Blue": {
        "name": "Dark Blue",
        "appearance_mode": "dark",
        "window_bg": "#141e30",
        "gradient_start": "#243b55",
        "gradient_end": "#141e30",
        "sidebar_bg": "#1b263b",
        "card_bg": "#233148",
        "textbox_bg": "#121a29",
        "chat_gradient_start": "#1b263b",
        "chat_gradient_end": "#0f1622",
        "input_bg": "#1b263b",
        "input_border": "#3b82f6",
        "primary_btn": "#0078fe",
        "primary_btn_hover": "#005ecb",
        "secondary_btn": "#2d3c54",
        "secondary_btn_hover": "#3d506e",
        "active_peer": "#0078fe",
        "active_peer_hover": "#005ecb",
        "normal_peer": "#233148",
        "normal_peer_hover": "#2e405e",
        "text_main": "#ffffff",
        "text_muted": "#94a3b8",
        "me_bubble_bg": "#0078fe",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#bfdbfe",
        "partner_bubble_bg": "#2b394e",
        "partner_bubble_text": "#f8fafc",
        "partner_bubble_name": "#38bdf8",
        "partner_bubble_time": "#94a3b8",
        "system_badge_bg": "#1e293b",
        "system_badge_text": "#fbbf24",
        "progress_fill": "#0078fe"
    },
    "Dracula": {
        "name": "Dracula",
        "appearance_mode": "dark",
        "window_bg": "#1e1f29",
        "gradient_start": "#382c4f",
        "gradient_end": "#1e1f29",
        "sidebar_bg": "#21222c",
        "card_bg": "#2d2f3d",
        "textbox_bg": "#191a21",
        "chat_gradient_start": "#282a36",
        "chat_gradient_end": "#17181f",
        "input_bg": "#282a36",
        "input_border": "#bd93f9",
        "primary_btn": "#bd93f9",
        "primary_btn_hover": "#9b6bdf",
        "secondary_btn": "#44475a",
        "secondary_btn_hover": "#6272a4",
        "active_peer": "#bd93f9",
        "active_peer_hover": "#9b6bdf",
        "normal_peer": "#343746",
        "normal_peer_hover": "#44475a",
        "text_main": "#f8f8f2",
        "text_muted": "#6272a4",
        "me_bubble_bg": "#bd93f9",
        "me_bubble_text": "#1e1f29",
        "me_bubble_time": "#44475a",
        "partner_bubble_bg": "#44475a",
        "partner_bubble_text": "#f8f8f2",
        "partner_bubble_name": "#50fa7b",
        "partner_bubble_time": "#8be9fd",
        "system_badge_bg": "#282a36",
        "system_badge_text": "#ffb86c",
        "progress_fill": "#bd93f9"
    },
    "Forest Green": {
        "name": "Forest Green",
        "appearance_mode": "dark",
        "window_bg": "#0f1c14",
        "gradient_start": "#1b3a28",
        "gradient_end": "#0f1c14",
        "sidebar_bg": "#16281d",
        "card_bg": "#203a2a",
        "textbox_bg": "#0c1710",
        "chat_gradient_start": "#182c20",
        "chat_gradient_end": "#09130d",
        "input_bg": "#1a3223",
        "input_border": "#4caf50",
        "primary_btn": "#2e7d32",
        "primary_btn_hover": "#1b5e20",
        "secondary_btn": "#2d4d38",
        "secondary_btn_hover": "#3c644a",
        "active_peer": "#2e7d32",
        "active_peer_hover": "#1b5e20",
        "normal_peer": "#203a2a",
        "normal_peer_hover": "#2c4e3a",
        "text_main": "#e8f5e9",
        "text_muted": "#81c784",
        "me_bubble_bg": "#2e7d32",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#c8e6c9",
        "partner_bubble_bg": "#264231",
        "partner_bubble_text": "#f1f8e9",
        "partner_bubble_name": "#81c784",
        "partner_bubble_time": "#a5d6a7",
        "system_badge_bg": "#193322",
        "system_badge_text": "#ffca28",
        "progress_fill": "#4caf50"
    },
    "Cyberpunk Neon": {
        "name": "Cyberpunk Neon",
        "appearance_mode": "dark",
        "window_bg": "#0c051a",
        "gradient_start": "#310d54",
        "gradient_end": "#0c051a",
        "sidebar_bg": "#160a2c",
        "card_bg": "#231145",
        "textbox_bg": "#080312",
        "chat_gradient_start": "#200b3d",
        "chat_gradient_end": "#05010a",
        "input_bg": "#1e0b38",
        "input_border": "#ff007f",
        "primary_btn": "#ff007f",
        "primary_btn_hover": "#d6006b",
        "secondary_btn": "#3d1b6e",
        "secondary_btn_hover": "#562799",
        "active_peer": "#ff007f",
        "active_peer_hover": "#d6006b",
        "normal_peer": "#27124c",
        "normal_peer_hover": "#3c1c73",
        "text_main": "#00f0ff",
        "text_muted": "#c084fc",
        "me_bubble_bg": "#ff007f",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#fbcfe8",
        "partner_bubble_bg": "#2d1354",
        "partner_bubble_text": "#00f0ff",
        "partner_bubble_name": "#ffe600",
        "partner_bubble_time": "#e9d5ff",
        "system_badge_bg": "#22093d",
        "system_badge_text": "#ffe600",
        "progress_fill": "#ff007f"
    },
    "Light Mode": {
        "name": "Light Mode",
        "appearance_mode": "light",
        "window_bg": "#f0f4f8",
        "gradient_start": "#dbeafe",
        "gradient_end": "#f8fafc",
        "sidebar_bg": "#e2e8f0",
        "card_bg": "#ffffff",
        "textbox_bg": "#ffffff",
        "chat_gradient_start": "#ffffff",
        "chat_gradient_end": "#f1f5f9",
        "input_bg": "#ffffff",
        "input_border": "#93c5fd",
        "primary_btn": "#0084ff",
        "primary_btn_hover": "#006bcf",
        "secondary_btn": "#cbd5e1",
        "secondary_btn_hover": "#94a3b8",
        "active_peer": "#0084ff",
        "active_peer_hover": "#006bcf",
        "normal_peer": "#f1f5f9",
        "normal_peer_hover": "#e2e8f0",
        "text_main": "#0f172a",
        "text_muted": "#64748b",
        "me_bubble_bg": "#0084ff",
        "me_bubble_text": "#ffffff",
        "me_bubble_time": "#dbeafe",
        "partner_bubble_bg": "#e2e8f0",
        "partner_bubble_text": "#0f172a",
        "partner_bubble_name": "#0284c7",
        "partner_bubble_time": "#64748b",
        "system_badge_bg": "#e0f2fe",
        "system_badge_text": "#0369a1",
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
        if config_dir is None:
            config_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_file = os.path.join(config_dir, "settings.json")

        self.themes: Dict[str, Dict[str, Any]] = dict(PRESET_THEMES)
        self.current_theme_name: str = "Dark Blue"
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []

        self.load_settings()

    def load_settings(self) -> None:
        """Đọc file settings.json nếu tồn tại."""
        if not os.path.exists(self.config_file):
            return
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                custom_themes = data.get("custom_themes", {})
                for name, th in custom_themes.items():
                    self.themes[name] = th

                saved_theme = data.get("current_theme", "Dark Blue")
                if saved_theme in self.themes:
                    self.current_theme_name = saved_theme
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

            base = dict(PRESET_THEMES["Dark Blue"])
            base.update(theme_data)
            self.themes[theme_name] = base
            self.save_settings()
            return theme_name
        except Exception:
            return None

    def get_theme(self, name: Optional[str] = None) -> Dict[str, Any]:
        """Lấy bảng màu của theme hiện tại hoặc theme được chỉ định."""
        target = name if name is not None else self.current_theme_name
        return self.themes.get(target, PRESET_THEMES["Dark Blue"])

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
