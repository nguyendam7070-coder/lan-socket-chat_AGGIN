# ui_gui/media_helper.py
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any, List, Optional, Tuple
import urllib.request
import customtkinter
from PIL import Image, ImageDraw, ImageGrab, ImageOps, ImageSequence

try:
    from ui_gui.icon_loader import ICONS_DIR
except ImportError:
    from .icon_loader import ICONS_DIR

try:
    from ui_gui.emoji_helper import COMMON_EMOTES, is_pure_emote
except ImportError:
    from .emoji_helper import COMMON_EMOTES, is_pure_emote

try:
    import cv2  # type: ignore
except ImportError:
    cv2 = None  # type: ignore

try:
    from ffpyplayer.player import MediaPlayer as _FFMediaPlayer  # type: ignore
except ImportError:
    _FFMediaPlayer = None  # type: ignore

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".ico"}
GIF_EXTS = {".gif"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".wmv", ".m4v"}
AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".wma"}


def detect_media_type(file_path: str) -> str:
    """Phân loại tệp theo phần mở rộng: image, gif, video, audio hoặc file."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in GIF_EXTS:
        return "gif"
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    if ext in AUDIO_EXTS:
        return "audio"
    return "file"


def create_audio_player(file_path: str, paused: bool = False) -> Any:
    """Tạo đối tượng phát âm thanh ffpyplayer (chỉ audio, tắt video) cho file video hoặc audio."""
    if _FFMediaPlayer is None or not file_path or not os.path.isfile(file_path):
        return None
    try:
        return _FFMediaPlayer(file_path, ff_opts={"vn": True, "paused": paused})
    except Exception:
        return None


def close_audio_player(player: Any) -> None:
    """Đóng và giải phóng tài nguyên của trình phát âm thanh ffpyplayer."""
    if player is not None:
        try:
            player.close_player()
        except Exception:
            pass


def get_audio_duration(file_path: str) -> float:
    """Lấy thời lượng (giây) của file âm thanh bằng ffpyplayer."""
    if _FFMediaPlayer is None or not file_path or not os.path.isfile(file_path):
        return 0.0
    player = None
    try:
        player = _FFMediaPlayer(file_path, ff_opts={"vn": True, "paused": True})
        deadline = time.perf_counter() + 1.0
        dur = 0.0
        while time.perf_counter() < deadline:
            meta = player.get_metadata() or {}
            dur = float(meta.get("duration") or 0.0)
            if dur > 0:
                break
            time.sleep(0.02)
        return max(0.0, dur)
    except Exception:
        return 0.0
    finally:
        close_audio_player(player)


def format_size(size_bytes: int) -> str:
    """Định dạng dung lượng byte sang B, KB, MB, GB."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def _fit_size(width: int, height: int, max_w: int, max_h: int) -> Tuple[int, int]:
    """Thu nhỏ kích thước `(width, height)` giữ nguyên tỷ lệ khung hình để vừa trong khung `(max_w, max_h)`."""
    if width <= 0 or height <= 0:
        return (max_w, max_h)
    scale = min(max_w / width, max_h / height, 1.0)
    return (max(1, int(width * scale)), max(1, int(height * scale)))


def round_image_corners(img: Image.Image, radius: int = 12) -> Image.Image:
    """Bo tròn 4 góc ảnh RGBA để hiển thị đẹp trực tiếp không cần khung nền bong bóng."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    r = min(radius, w // 4, h // 4)
    if r <= 1:
        return rgba
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(rgba, (0, 0), mask)
    return out


def add_play_overlay(img: Image.Image) -> Image.Image:
    """Đặt icon circle-play.png ở giữa thumbnail video kiểu Messenger."""
    out = img.convert("RGBA").copy()
    w, h = out.size
    d = max(32, min(56, min(w, h) // 3))
    cx, cy = w // 2, h // 2
    r = d // 2
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(15, 23, 42, 130))

    circle_play_path = ICONS_DIR / "circle-play.png"
    if circle_play_path.exists():
        try:
            with Image.open(circle_play_path) as icon:
                rgba = icon.convert("RGBA").resize((d, d), Image.Resampling.LANCZOS)
                _, _, _, alpha = rgba.split()
                white_icon = Image.merge(
                    "RGBA",
                    (
                        Image.new("L", (d, d), 255),
                        Image.new("L", (d, d), 255),
                        Image.new("L", (d, d), 255),
                        alpha,
                    ),
                )
                overlay.paste(white_icon, (cx - r, cy - r), white_icon)
                return Image.alpha_composite(out, overlay)
        except Exception:
            pass

    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 220), width=2)
    tri_r = max(6, int(r * 0.42))
    offset_x = max(2, int(r * 0.1))
    draw.polygon(
        [
            (cx - tri_r // 2 + offset_x, cy - tri_r),
            (cx - tri_r // 2 + offset_x, cy + tri_r),
            (cx + tri_r + offset_x, cy),
        ],
        fill=(255, 255, 255, 245),
    )
    return Image.alpha_composite(out, overlay)


def load_image_preview(
    file_path: str,
    max_size: Tuple[int, int] = (260, 220),
    corner_radius: int = 12,
) -> Optional[customtkinter.CTkImage]:
    """Nạp ảnh tĩnh từ đĩa, bo góc nhẹ và thu gọn theo kích thước khung chat."""
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        with Image.open(file_path) as img:
            img = ImageOps.exif_transpose(img).convert("RGBA")
            new_size = _fit_size(img.width, img.height, max_size[0], max_size[1])
            resized = img.resize(new_size, Image.Resampling.LANCZOS)
            if corner_radius > 0:
                resized = round_image_corners(resized, radius=corner_radius)
            return customtkinter.CTkImage(light_image=resized, dark_image=resized, size=new_size)
    except Exception:
        return None


def load_gif_frames(
    file_path: str,
    max_size: Tuple[int, int] = (250, 210),
    corner_radius: int = 12,
) -> Tuple[List[customtkinter.CTkImage], List[int]]:
    """Tách toàn bộ khung hình và thời gian trễ (ms) của ảnh động GIF."""
    frames: List[customtkinter.CTkImage] = []
    delays: List[int] = []
    if not file_path or not os.path.isfile(file_path):
        return frames, delays
    try:
        with Image.open(file_path) as img:
            new_size = _fit_size(img.width, img.height, max_size[0], max_size[1])
            for frame in ImageSequence.Iterator(img):
                rgba = frame.convert("RGBA").resize(new_size, Image.Resampling.LANCZOS)
                if corner_radius > 0:
                    rgba = round_image_corners(rgba, radius=corner_radius)
                ctk_img = customtkinter.CTkImage(light_image=rgba, dark_image=rgba, size=new_size)
                frames.append(ctk_img)
                dur = int(frame.info.get("duration", img.info.get("duration", 80)) or 80)
                delays.append(max(40, min(dur, 1000)))
    except Exception:
        return [], []
    return frames, delays


def _hbitmap_to_pil(hbmp: int) -> Optional[Image.Image]:
    """Chuyển HBITMAP của Windows thành ảnh PIL RGBA."""
    class BITMAP(ctypes.Structure):
        _fields_ = [
            ("bmType", ctypes.c_long),
            ("bmWidth", ctypes.c_long),
            ("bmHeight", ctypes.c_long),
            ("bmWidthBytes", ctypes.c_long),
            ("bmPlanes", wintypes.WORD),
            ("bmBitsPixel", wintypes.WORD),
            ("bmBits", ctypes.c_void_p),
        ]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD),
            ("biWidth", ctypes.c_long),
            ("biHeight", ctypes.c_long),
            ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD),
            ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD),
            ("biXPelsPerMeter", ctypes.c_long),
            ("biYPelsPerMeter", ctypes.c_long),
            ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    gdi32 = ctypes.windll.gdi32
    user32 = ctypes.windll.user32
    bmp = BITMAP()
    if not gdi32.GetObjectW(hbmp, ctypes.sizeof(bmp), ctypes.byref(bmp)):
        return None
    w, h = bmp.bmWidth, bmp.bmHeight
    if w <= 0 or h <= 0:
        return None

    bmi = BITMAPINFOHEADER()
    bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0

    buf = ctypes.create_string_buffer(w * h * 4)
    hdc = user32.GetDC(None)
    try:
        lines = gdi32.GetDIBits(hdc, hbmp, 0, h, buf, ctypes.byref(bmi), 0)
    finally:
        user32.ReleaseDC(None, hdc)

    if lines != h:
        return None
    return Image.frombuffer("RGBA", (w, h), buf.raw, "raw", "BGRA", 0, 1).copy()


def _extract_windows_shell_thumb(file_path: str, size: int = 260) -> Optional[Image.Image]:
    """Lấy ảnh thumbnail video qua Windows Shell IShellItemImageFactory."""
    if os.name != "nt" or not os.path.isfile(file_path):
        return None

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    class SIZE(ctypes.Structure):
        _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]

    iid = GUID(0xBCC18B79, 0xBA16, 0x442F, (ctypes.c_ubyte * 8)(0x80, 0xC4, 0x8A, 0x59, 0xC3, 0x0C, 0x46, 0x3B))
    ole32 = ctypes.windll.ole32
    shell32 = ctypes.windll.shell32
    gdi32 = ctypes.windll.gdi32

    ole32.CoInitialize(None)
    item = ctypes.c_void_p()
    hr = shell32.SHCreateItemFromParsingName(os.path.abspath(file_path), None, ctypes.byref(iid), ctypes.byref(item))
    if hr != 0 or not item:
        return None

    hbmp = wintypes.HBITMAP()
    try:
        vtbl = ctypes.cast(ctypes.cast(item, ctypes.POINTER(ctypes.c_void_p)).contents, ctypes.POINTER(ctypes.c_void_p))
        get_image = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, SIZE, ctypes.c_int, ctypes.POINTER(wintypes.HBITMAP))(vtbl[3])
        if get_image(item, SIZE(size, size), 0x08 | 0x04, ctypes.byref(hbmp)) != 0 or not hbmp:
            if get_image(item, SIZE(size, size), 0, ctypes.byref(hbmp)) != 0 or not hbmp:
                return None
        return _hbitmap_to_pil(hbmp.value)
    except Exception:
        return None
    finally:
        if hbmp:
            gdi32.DeleteObject(hbmp)
        try:
            vtbl = ctypes.cast(ctypes.cast(item, ctypes.POINTER(ctypes.c_void_p)).contents, ctypes.POINTER(ctypes.c_void_p))
            release_fn = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
            release_fn(item)
        except Exception:
            pass


def extract_video_thumbnail(
    file_path: str,
    max_size: Tuple[int, int] = (280, 190),
    corner_radius: int = 12,
    with_play_icon: bool = True,
) -> Optional[customtkinter.CTkImage]:
    """Trích xuất khung hình đại diện của video (bo góc + nút Play kiểu Messenger)."""
    if not file_path or not os.path.isfile(file_path):
        return None

    pil_img: Optional[Image.Image] = None
    if cv2 is not None:
        try:
            cap = cv2.VideoCapture(file_path)
            ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(rgb).convert("RGBA")
        except Exception:
            pil_img = None

    if pil_img is None:
        pil_img = _extract_windows_shell_thumb(file_path, size=max_size[0])

    if pil_img is None:
        return None

    new_size = _fit_size(pil_img.width, pil_img.height, max_size[0], max_size[1])
    resized = pil_img.resize(new_size, Image.Resampling.LANCZOS)
    if corner_radius > 0:
        resized = round_image_corners(resized, radius=corner_radius)
    if with_play_icon:
        resized = add_play_overlay(resized)
    return customtkinter.CTkImage(light_image=resized, dark_image=resized, size=new_size)


def open_file_external(file_path: str) -> None:
    """Mở tệp tin bằng ứng dụng mặc định của hệ điều hành."""
    if not file_path or not os.path.exists(file_path):
        return
    try:
        if os.name == "nt":
            os.startfile(os.path.abspath(file_path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", file_path])
        else:
            subprocess.Popen(["xdg-open", file_path])
    except Exception:
        pass


def play_video_player(file_path: str) -> None:
    """Mở trình phát video tích hợp (WPF MediaElement trên Windows) có nút Phát/Tạm dừng/Tua."""
    if not file_path or not os.path.isfile(file_path):
        return
    if os.name != "nt":
        open_file_external(file_path)
        return

    abs_path = os.path.abspath(file_path).replace("'", "''")
    title = os.path.basename(file_path).replace("'", "''")
    ps_script = f"""
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$win = New-Object System.Windows.Window
$win.Title = 'LANMESS Player - {title}'
$win.Width = 760
$win.Height = 500
$win.Background = [System.Windows.Media.Brushes]::Black
$win.WindowStartupLocation = 'CenterScreen'

$grid = New-Object System.Windows.Controls.Grid
$row0 = New-Object System.Windows.Controls.RowDefinition
$row0.Height = '*'
$row1 = New-Object System.Windows.Controls.RowDefinition
$row1.Height = 'Auto'
$grid.RowDefinitions.Add($row0)
$grid.RowDefinitions.Add($row1)

$media = New-Object System.Windows.Controls.MediaElement
$media.Source = New-Object System.Uri('{abs_path}')
$media.LoadedBehavior = 'Manual'
$media.UnloadedBehavior = 'Stop'
$media.Stretch = 'Uniform'
[System.Windows.Controls.Grid]::SetRow($media, 0)
$grid.Children.Add($media) | Out-Null

$bar = New-Object System.Windows.Controls.StackPanel
$bar.Orientation = 'Horizontal'
$bar.Background = [System.Windows.Media.SolidColorBrush]::new([System.Windows.Media.Color]::FromRgb(24,32,48))
$bar.Height = 46
[System.Windows.Controls.Grid]::SetRow($bar, 1)

$btnPlay = New-Object System.Windows.Controls.Button
$btnPlay.Content = '  Phat  '
$btnPlay.Margin = '8,6,4,6'
$btnPause = New-Object System.Windows.Controls.Button
$btnPause.Content = '  Tam dung  '
$btnPause.Margin = '4,6,4,6'
$btnStop = New-Object System.Windows.Controls.Button
$btnStop.Content = '  Dung  '
$btnStop.Margin = '4,6,8,6'

$slider = New-Object System.Windows.Controls.Slider
$slider.Width = 380
$slider.VerticalAlignment = 'Center'
$slider.Margin = '8,0,8,0'

$bar.Children.Add($btnPlay) | Out-Null
$bar.Children.Add($btnPause) | Out-Null
$bar.Children.Add($btnStop) | Out-Null
$bar.Children.Add($slider) | Out-Null
$grid.Children.Add($bar) | Out-Null
$win.Content = $grid

$timer = New-Object System.Windows.Threading.DispatcherTimer
$timer.Interval = [TimeSpan]::FromMilliseconds(250)
$script:dragging = $false

$media.Add_MediaOpened({{
    if ($media.NaturalDuration.HasTimeSpan) {{
        $slider.Maximum = $media.NaturalDuration.TimeSpan.TotalSeconds
    }}
}})
$timer.Add_Tick({{
    if (-not $script:dragging -and $media.NaturalDuration.HasTimeSpan) {{
        $slider.Value = $media.Position.TotalSeconds
    }}
}})
$slider.Add_PreviewMouseLeftButtonDown({{ $script:dragging = $true }})
$slider.Add_PreviewMouseLeftButtonUp({{
    $script:dragging = $false
    $media.Position = [TimeSpan]::FromSeconds($slider.Value)
}})
$btnPlay.Add_Click({{ $media.Play() }})
$btnPause.Add_Click({{ $media.Pause() }})
$btnStop.Add_Click({{ $media.Stop(); $slider.Value = 0 }})
$win.Add_Closed({{ $timer.Stop(); $media.Close() }})

$timer.Start()
$media.Play()
$win.ShowDialog() | Out-Null
"""
    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            ["powershell", "-NoProfile", "-STA", "-Command", ps_script],
            creationflags=creationflags,
        )
    except Exception:
        open_file_external(file_path)


def _get_clipboard_dir() -> str:
    """Tạo (nếu chưa có) và trả về thư mục tạm `downloads/_clipboard` lưu ảnh/GIF dán từ Clipboard."""
    clip_dir = os.path.join("downloads", "_clipboard")
    os.makedirs(clip_dir, exist_ok=True)
    return clip_dir


def _read_win32_clipboard_bytes(format_name: str) -> Optional[bytes]:
    """Đọc dữ liệu nhị phân theo định dạng đăng ký trên Windows Clipboard (vd: 'GIF', 'HTML Format')."""
    if os.name != "nt":
        return None
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    fmt = user32.RegisterClipboardFormatW(format_name)
    if not fmt or not user32.IsClipboardFormatAvailable(fmt):
        return None
    if not user32.OpenClipboard(None):
        return None
    try:
        handle = user32.GetClipboardData(fmt)
        if not handle:
            return None
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return None
        try:
            size = kernel32.GlobalSize(handle)
            if size <= 0:
                return None
            return ctypes.string_at(ptr, size)
        finally:
            kernel32.GlobalUnlock(handle)
    except Exception:
        return None
    finally:
        user32.CloseClipboard()


def _extract_gif_url_from_text(text: str) -> Optional[str]:
    """Kiểm tra chuỗi dán vào có phải liên kết ảnh/GIF trực tiếp (đuôi media hoặc GIPHY/Tenor) hay không."""
    clean = text.strip()
    if re.match(r"^https?://\S+\.(gif|webp|png|jpg|jpeg)(\?\S*)?$", clean, re.IGNORECASE):
        return clean
    if re.match(r"^https?://media\d*\.giphy\.com/\S+$", clean, re.IGNORECASE):
        return clean
    if re.match(r"^https?://media\.tenor\.com/\S+$", clean, re.IGNORECASE):
        return clean
    return None


def extract_clipboard_media() -> Optional[Tuple[str, str]]:
    """Kiểm tra Clipboard xem có tệp media / ảnh / GIF từ Windows (Win + . hoặc Explorer) không."""
    # 1. Thử đọc định dạng nhị phân 'GIF' trực tiếp trên Windows Clipboard
    gif_bytes = _read_win32_clipboard_bytes("GIF")
    if gif_bytes and gif_bytes[:4] == b"GIF8":
        dest = os.path.join(_get_clipboard_dir(), f"win_gif_{int(time.time() * 1000)}.gif")
        with open(dest, "wb") as f:
            f.write(gif_bytes)
        return ("file", dest)

    # 2. Thử đọc CF_HDROP (danh sách file) hoặc ảnh chụp màn hình qua ImageGrab
    try:
        clip_obj = ImageGrab.grabclipboard()
        if isinstance(clip_obj, list):
            for item in clip_obj:
                if isinstance(item, str) and os.path.isfile(item):
                    return ("file", item)
        elif isinstance(clip_obj, Image.Image):
            is_anim = bool(getattr(clip_obj, "is_animated", False))
            ext = ".gif" if is_anim else ".png"
            dest = os.path.join(_get_clipboard_dir(), f"clip_{int(time.time() * 1000)}{ext}")
            if is_anim:
                clip_obj.save(dest, save_all=True)
            else:
                clip_obj.save(dest)
            return ("file", dest)
    except Exception:
        pass

    # 3. Thử đọc HTML Format (khi Win + . dán <img src="https://...gif">)
    html_bytes = _read_win32_clipboard_bytes("HTML Format")
    if html_bytes:
        html_str = html_bytes.decode("utf-8", errors="ignore")
        m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', html_str, re.IGNORECASE)
        if m:
            url = m.group(1).strip()
            if url.startswith(("http://", "https://")):
                return ("url", url)

    return None


def check_text_is_gif_url(text: str) -> Optional[str]:
    """Kiểm tra văn bản dán vào có phải URL GIF từ Win + . (GIPHY/Tenor) không."""
    return _extract_gif_url_from_text(text)


def download_media_url(url: str) -> Optional[str]:
    """Tải GIF/ảnh từ URL về thư mục tạm downloads/_clipboard để gửi qua LAN."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "LANMESS/1.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = resp.read()
            ctype = (resp.headers.get("Content-Type") or "").lower()
        if not data:
            return None
        if data[:4] == b"GIF8" or "gif" in ctype or ".gif" in url.lower():
            ext = ".gif"
        elif data[:8] == b"\x89PNG\r\n\x1a\n" or "png" in ctype:
            ext = ".png"
        elif data[:4] == b"RIFF" or "webp" in ctype:
            ext = ".webp"
        else:
            ext = ".gif"
        dest = os.path.join(_get_clipboard_dir(), f"win_gif_{int(time.time() * 1000)}{ext}")
        with open(dest, "wb") as f:
            f.write(data)
        return dest
    except Exception:
        return None
