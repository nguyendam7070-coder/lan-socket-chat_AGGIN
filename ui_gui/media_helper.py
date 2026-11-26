"""
Module: ui_gui/media_helper.py
Mục đích: Nhận diện loại tệp phương tiện (ảnh, GIF, video, file), nạp thumbnail/khung hình
và hỗ trợ phát GIF/video trực tiếp hoặc qua trình phát tích hợp Windows.
"""

import ctypes
from ctypes import wintypes
import os
import subprocess
import sys
import unicodedata
from typing import List, Optional, Tuple
import customtkinter
from PIL import Image, ImageOps, ImageSequence

try:
    import cv2  # type: ignore
except ImportError:
    cv2 = None  # type: ignore

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".ico"}
GIF_EXTS = {".gif"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".wmv", ".m4v"}

COMMON_EMOTES: List[str] = [
    "😀", "😂", "🥰", "😍", "😎", "🥳",
    "😭", "😡", "🤔", "😴", "🤩", "🙏",
    "👍", "👎", "❤️", "🔥", "🎉", "👏",
    "💯", "✨", "🫶", "🤝", "😢", "🤣",
]


def detect_media_type(file_path: str) -> str:
    """Phân loại tệp theo phần mở rộng: image, gif, video hoặc file."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in GIF_EXTS:
        return "gif"
    if ext in IMAGE_EXTS:
        return "image"
    if ext in VIDEO_EXTS:
        return "video"
    return "file"


def is_pure_emote(text: str) -> bool:
    """Kiểm tra chuỗi có phải tin nhắn chỉ gồm biểu tượng cảm xúc (emote) hay không."""
    stripped = text.strip()
    if not stripped or len(stripped) > 16:
        return False
    has_symbol = False
    for ch in stripped:
        if ch.isspace() or ch in ("\ufe0f", "\u200d"):
            continue
        cat = unicodedata.category(ch)
        if cat.startswith(("So", "Sk")) or ord(ch) >= 0x1F300:
            has_symbol = True
        else:
            return False
    return has_symbol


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
    if width <= 0 or height <= 0:
        return (max_w, max_h)
    scale = min(max_w / width, max_h / height, 1.0)
    return (max(1, int(width * scale)), max(1, int(height * scale)))


def load_image_preview(
    file_path: str,
    max_size: Tuple[int, int] = (260, 220),
) -> Optional[customtkinter.CTkImage]:
    """Nạp ảnh tĩnh từ đĩa và thu gọn theo kích thước khung chat."""
    if not file_path or not os.path.isfile(file_path):
        return None
    try:
        with Image.open(file_path) as img:
            img = ImageOps.exif_transpose(img).convert("RGBA")
            new_size = _fit_size(img.width, img.height, max_size[0], max_size[1])
            resized = img.resize(new_size, Image.Resampling.LANCZOS)
            return customtkinter.CTkImage(light_image=resized, dark_image=resized, size=new_size)
    except Exception:
        return None


def load_gif_frames(
    file_path: str,
    max_size: Tuple[int, int] = (250, 210),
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
    max_size: Tuple[int, int] = (250, 165),
) -> Optional[customtkinter.CTkImage]:
    """Trích xuất khung hình đại diện của video để hiển thị trực tiếp trong khung chat."""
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
