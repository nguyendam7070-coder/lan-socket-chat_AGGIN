"""
Module: ui_gui/emoji_helper.py
Mục đích: Chuẩn hóa Unicode emoji (sửa lỗi cặp surrogate từ Windows Win + .),
tách chuỗi văn bản và cụm emoji (grapheme), và kết xuất ảnh emoji màu sắc nét
từ bộ Twemoji cục bộ (ưu tiên) kèm fallback Segoe UI Emoji màu qua Pillow.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import sys
import weakref
import customtkinter
from PIL import Image, ImageTk

try:
    from core_common.emoji_text import (
        format_unread_preview,
        has_emoji,
        is_pure_emote,
        normalize_emoji_text,
        split_text_and_emojis,
    )
except ImportError:
    from ..core_common.emoji_text import (
        format_unread_preview,
        has_emoji,
        is_pure_emote,
        normalize_emoji_text,
        split_text_and_emojis,
    )

def _resolve_emotes_dir() -> Path:
    """Tìm đường dẫn thư mục chứa ảnh Twemoji (`assets/emotes`), ưu tiên gói `_MEIPASS` khi đóng gói exe."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "ui_gui" / "assets" / "emotes"
        if bundled.exists():
            return bundled
    return Path(__file__).resolve().parent / "assets" / "emotes"


EMOTES_DIR = _resolve_emotes_dir()

EMOTE_CATEGORIES: List[Tuple[str, List[str]]] = [
    (
        "Mặt cười",
        [
            "😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣",
            "😊", "😇", "🙂", "🙃", "😉", "😌", "😍", "🥰",
            "😘", "😋", "😛", "😜", "🤪", "🤨", "🧐", "🤓",
            "😎", "🤩", "🥳", "🫠", "🫡", "🤗", "🤔", "🤭",
        ],
    ),
    (
        "Cảm xúc",
        [
            "😏", "😒", "😞", "😔", "😟", "😕", "🙁", "😣",
            "😖", "😫", "😩", "🥺", "😢", "😭", "😤", "😠",
            "😡", "🤯", "😳", "🥵", "🥶", "😱", "😨", "😰",
            "🤫", "😶", "😐", "🙄", "😮", "😲", "🥱", "😴",
            "🤤", "😵", "🤢", "🤮", "🤧", "😷", "🤒", "🤑", "🤠",
        ],
    ),
    (
        "Cử chỉ",
        [
            "👍", "👎", "👊", "✊", "👏", "🙌", "🫶", "🤝",
            "🙏", "✌️", "🤞", "🤟", "🤘", "👌", "🤌", "👋",
            "🤙", "💪",
        ],
    ),
    (
        "Biểu tượng",
        [
            "❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍",
            "💔", "💕", "💖", "💘", "🔥", "✨", "⭐", "🌟",
            "💯", "🎉", "🎊", "🏆", "👀",
        ],
    ),
]

COMMON_EMOTES: List[str] = [em for _, items in EMOTE_CATEGORIES for em in items]

_pil_cache: Dict[Tuple[str, int], Optional[Image.Image]] = {}
_photo_cache: "weakref.WeakKeyDictionary[Any, Dict[Tuple[str, int], ImageTk.PhotoImage]]" = weakref.WeakKeyDictionary()
_ctk_cache: Dict[Tuple[str, int], customtkinter.CTkImage] = {}


def _twemoji_candidate_paths(emoji: str) -> List[Path]:
    """Tạo danh sách tên file Twemoji có thể khớp với chuỗi emoji."""
    cps_full = [f"{ord(c):x}" for c in emoji]
    cps_no_vs = [f"{ord(c):x}" for c in emoji if ord(c) != 0xFE0F]
    candidates: List[Path] = []
    for cps in (cps_no_vs, cps_full):
        if cps:
            name = "-".join(cps) + ".png"
            p = EMOTES_DIR / name
            if p not in candidates:
                candidates.append(p)
    return candidates


def get_emoji_pil_image(emoji: str, size: int = 24) -> Optional[Image.Image]:
    """
    Lấy ảnh RGBA của emoji từ bộ Twemoji PNG cục bộ trong ui_gui/assets/emotes/.
    """
    clean = normalize_emoji_text(emoji)
    if not clean:
        return None

    key = (clean, size)
    if key in _pil_cache:
        return _pil_cache[key]

    result: Optional[Image.Image] = None
    for path in _twemoji_candidate_paths(clean):
        if path.is_file():
            try:
                with Image.open(path) as im:
                    rgba = im.convert("RGBA")
                    if rgba.size != (size, size):
                        rgba = rgba.resize((size, size), Image.Resampling.LANCZOS)
                    result = rgba.copy()
                    break
            except Exception:
                result = None

    _pil_cache[key] = result
    return result


def get_emoji_photo_image(emoji: str, size: int = 20, master: Any = None) -> Optional[ImageTk.PhotoImage]:
    """Trả về ImageTk.PhotoImage đã cache theo root window để nhúng vào tkinter.Text."""
    clean = normalize_emoji_text(emoji)
    root = master.winfo_toplevel() if master is not None and hasattr(master, "winfo_toplevel") else None
    if root is not None:
        root_cache = _photo_cache.setdefault(root, {})
        if (clean, size) in root_cache:
            return root_cache[(clean, size)]

    pil_img = get_emoji_pil_image(clean, size=size)
    if pil_img is None:
        return None
    try:
        photo = ImageTk.PhotoImage(pil_img, master=root or master)
        if root is not None:
            _photo_cache.setdefault(root, {})[(clean, size)] = photo
        return photo
    except Exception:
        return None


def get_emoji_ctk_image(emoji: str, size: int = 24) -> Optional[customtkinter.CTkImage]:
    """Trả về CTkImage đã cache để hiển thị trên CTkButton / CTkLabel."""
    clean = normalize_emoji_text(emoji)
    cache_key = (clean, size)
    if cache_key in _ctk_cache:
        return _ctk_cache[cache_key]

    pil_img = get_emoji_pil_image(clean, size=size)
    if pil_img is None:
        return None
    ctk_img = customtkinter.CTkImage(light_image=pil_img, dark_image=pil_img, size=(size, size))
    _ctk_cache[cache_key] = ctk_img
    return ctk_img
