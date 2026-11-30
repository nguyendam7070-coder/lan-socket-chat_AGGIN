# ui_gui/icon_loader.py
from pathlib import Path
import sys
from typing import Optional, Tuple
import customtkinter
from PIL import Image, ImageDraw, ImageFont


def _resolve_icons_dir() -> Path:
    """Tìm đường dẫn thư mục chứa icon PNG (`assets/icons`), ưu tiên gói `_MEIPASS` khi đóng gói exe."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "ui_gui" / "assets" / "icons"
        if bundled.exists():
            return bundled
    return Path(__file__).resolve().parent / "assets" / "icons"


ICONS_DIR = _resolve_icons_dir()


def get_app_icon_path() -> Optional[str]:
    """Trả về đường dẫn file app_icon.ico nếu tồn tại."""
    ico = ICONS_DIR.parent / "app_icon.ico"
    return str(ico) if ico.exists() else None


def apply_window_icon(window: object) -> None:
    """Đặt icon ứng dụng cho cả thanh tiêu đề cửa sổ và thanh taskbar Windows."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LANMESS.App.1.0")
        except Exception:
            pass
    ico_path = get_app_icon_path()
    if not ico_path:
        return

    def _set_ico() -> None:
        """Gán file icon .ico cho cửa sổ nếu cửa sổ còn tồn tại."""
        try:
            if hasattr(window, "winfo_exists") and not window.winfo_exists():
                return
            window.iconbitmap(ico_path)  # type: ignore[attr-defined]
        except Exception:
            pass

    _set_ico()
    try:
        window.after(220, _set_ico)  # type: ignore[attr-defined]
    except Exception:
        pass


def load_icon(
    filename: str,
    size: Tuple[int, int] = (18, 18),
    auto_invert_dark: bool = True,
) -> Optional[customtkinter.CTkImage]:
    """Nạp file icon PNG từ ui_gui/assets/icons dưới dạng CTkImage."""
    icon_path = ICONS_DIR / filename
    if not icon_path.exists():
        return None
    try:
        light_img = Image.open(icon_path).convert("RGBA")
        if auto_invert_dark and filename not in ("green_dot.png", "yellow_dot.png"):
            _, _, _, alpha = light_img.split()
            white_ch = Image.new("L", light_img.size, 248)
            dark_img = Image.merge("RGBA", (white_ch, white_ch, white_ch, alpha))
        else:
            dark_img = light_img
        return customtkinter.CTkImage(light_image=light_img, dark_image=dark_img, size=size)
    except Exception:
        return None


def load_tinted_icon(
    filename: str,
    size: Tuple[int, int] = (16, 16),
    color_hex: str = "#ffffff",
) -> Optional[customtkinter.CTkImage]:
    """Nạp icon PNG và nhuộm sang một màu hex cố định (dùng trên nền bong bóng hoặc badge)."""
    icon_path = ICONS_DIR / filename
    if not icon_path.exists():
        return None
    try:
        img = Image.open(icon_path).convert("RGBA")
        if img.size != size:
            img = img.resize(size, Image.Resampling.LANCZOS)
        _, _, _, alpha = img.split()
        hex_clean = color_hex.lstrip("#")
        r, g, b = (int(hex_clean[i:i + 2], 16) for i in (0, 2, 4))
        tinted = Image.merge(
            "RGBA",
            (
                Image.new("L", size, r),
                Image.new("L", size, g),
                Image.new("L", size, b),
                alpha,
            ),
        )
        return customtkinter.CTkImage(light_image=tinted, dark_image=tinted, size=size)
    except Exception:
        return None


def _get_avatar_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Tìm font chữ đậm đẹp trên hệ thống để vẽ chữ cái đầu của tên."""
    for font_name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(font_name, font_size)
        except Exception:
            continue
    return ImageFont.load_default()


def create_avatar_with_status(
    name: str,
    status: str = "online",
    size: int = 38,
    dot_size: int = 12,
) -> customtkinter.CTkImage:
    """Tạo ảnh đại diện hình tròn trắng không viền, ở giữa là chữ cái in hoa đầu tiên,"""
    scale = 4
    canvas_size = size * scale
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Hình tròn trắng không viền
    draw.ellipse((0, 0, canvas_size - 1, canvas_size - 1), fill="#ffffff")

    # Chữ cái in hoa đầu tiên ở chính giữa
    initial = (name.strip()[0].upper()) if name and name.strip() else "?"
    font = _get_avatar_font(int(canvas_size * 0.48))
    bbox = draw.textbbox((0, 0), initial, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = (canvas_size - text_w) / 2 - bbox[0]
    text_y = (canvas_size - text_h) / 2 - bbox[1]
    draw.text((text_x, text_y), initial, fill="#0f172a", font=font)

    # Thu nhỏ mượt về kích thước hiển thị
    avatar = img.resize((size, size), Image.Resampling.LANCZOS)

    # Đè icon chấm trạng thái ở góc phải dưới
    status_lower = status.lower() if status else "online"
    dot_filename = "green_dot.png" if status_lower == "online" else "yellow_dot.png"
    dot_path = ICONS_DIR / dot_filename
    if dot_path.exists():
        dot_img = Image.open(dot_path).convert("RGBA").resize(
            (dot_size, dot_size), Image.Resampling.LANCZOS
        )
        pos = (size - dot_size, size - dot_size)
        avatar.paste(dot_img, pos, dot_img)
    else:
        dot_draw = ImageDraw.Draw(avatar)
        dot_color = "#22c55e" if status_lower == "online" else "#eab308"
        dot_draw.ellipse(
            (size - dot_size, size - dot_size, size - 1, size - 1),
            fill=dot_color,
        )

    return customtkinter.CTkImage(light_image=avatar, dark_image=avatar, size=(size, size))


def create_theme_dot_icon(size: int = 10) -> customtkinter.CTkImage:
    """Tạo icon dấu chấm tròn: màu đen trên nền trắng, màu trắng trên nền đen."""
    scale = 4
    canvas_size = size * scale

    light_img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    ImageDraw.Draw(light_img).ellipse((0, 0, canvas_size - 1, canvas_size - 1), fill="#0f172a")
    light_img = light_img.resize((size, size), Image.Resampling.LANCZOS)

    dark_img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    ImageDraw.Draw(dark_img).ellipse((0, 0, canvas_size - 1, canvas_size - 1), fill="#f8fafc")
    dark_img = dark_img.resize((size, size), Image.Resampling.LANCZOS)

    return customtkinter.CTkImage(light_image=light_img, dark_image=dark_img, size=(size, size))


def create_empty_icon(size: int = 10) -> customtkinter.CTkImage:
    """Tạo icon trong suốt giữ căn lề ngang cho dòng chưa chọn."""
    empty = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    return customtkinter.CTkImage(light_image=empty, dark_image=empty, size=(size, size))


def create_play_icon(size: int = 14) -> customtkinter.CTkImage:
    """Tạo icon Play tam giác sắc nét, tự đổi màu theo theme sáng/tối."""
    scale = 4
    c = size * scale
    imgs = []
    for color in ("#0f172a", "#f8fafc"):
        im = Image.new("RGBA", (c, c), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [
            (int(c * 0.24), int(c * 0.14)),
            (int(c * 0.24), int(c * 0.86)),
            (int(c * 0.86), int(c * 0.50)),
        ]
        d.polygon(pts, fill=color)
        imgs.append(im.resize((size, size), Image.Resampling.LANCZOS))
    return customtkinter.CTkImage(light_image=imgs[0], dark_image=imgs[1], size=(size, size))


def create_pause_icon(size: int = 14) -> customtkinter.CTkImage:
    """Tạo icon Pause hai vạch dọc sắc nét, tự đổi màu theo theme sáng/tối."""
    scale = 4
    c = size * scale
    imgs = []
    for color in ("#0f172a", "#f8fafc"):
        im = Image.new("RGBA", (c, c), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = max(2, int(c * 0.08))
        d.rounded_rectangle((int(c * 0.20), int(c * 0.16), int(c * 0.41), int(c * 0.84)), radius=r, fill=color)
        d.rounded_rectangle((int(c * 0.59), int(c * 0.16), int(c * 0.80), int(c * 0.84)), radius=r, fill=color)
        imgs.append(im.resize((size, size), Image.Resampling.LANCZOS))
    return customtkinter.CTkImage(light_image=imgs[0], dark_image=imgs[1], size=(size, size))
