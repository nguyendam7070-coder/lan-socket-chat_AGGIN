** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 🛠️ TÀI LIỆU 02: HƯỚNG DẪN TẢI DỰ ÁN, CÀI ĐẶT THƯ VIỆN & GIT
*(Dành cho các thành viên trong nhóm khi mới bắt đầu trên máy tính của mình)*

---

## BƯỚC 1: KIỂM TRA PYTHON VÀ GIT TRÊN MÁY TÍNH

Trước tiên, hãy đảm bảo máy tính Windows của bạn đã cài đặt **Python 3.10 trở lên** và **Git**:

1. **Kiểm tra Python:** Mở PowerShell hoặc CMD, gõ:
   ```powershell
   python --version
   ```
   *(Nếu chưa có, tải tại [python.org/downloads](https://www.python.org/downloads/) — nhớ tích chọn ô **"Add Python to PATH"** khi cài).*

2. **Kiểm tra Git:** Gõ:
   ```powershell
   git --version
   ```
   *(Nếu chưa có, tải tại [git-scm.com/download/win](https://git-scm.com/download/win) và bấm Next liên tục để cài).*

3. **Khai báo tên và email cho Git (Chỉ cần làm 1 lần duy nhất trên máy):**
   ```powershell
   git config --global user.name "Ten Cua Ban"
   git config --global user.email "email_github_cua_ban@gmail.com"
   ```

---

## BƯỚC 2: TẢI DỰ ÁN TỪ GITHUB VỀ MÁY (CLONE)

1. Mở **VS Code**.
2. Nhấn tổ hợp phím `` Ctrl + ` `` để mở cửa sổ **Terminal** ở bên dưới.
3. Di chuyển đến ổ đĩa bạn muốn lưu bài (ví dụ ổ `D:`):
   ```powershell
   cd D:\
   ```
4. Chạy lệnh tải dự án từ kho GitHub của nhóm về máy:
   ```powershell
   git clone https://github.com/nguyendam7070-coder/lan-socket-chat_AGGIN.git
   ```
5. Trên menu VS Code, chọn **`File` $\rightarrow$ `Open Folder...`** và chọn thư mục **`lan-socket-chat_AGGIN`** vừa tải về.

---

## BƯỚC 3: TẠO MÔI TRƯỜNG ẢO (`.venv`) VÀ CÀI THƯ VIỆN GIAO DIỆN

Vì thư mục `.venv` rất nặng nên không đẩy lên GitHub. Mỗi thành viên sau khi tải code về chỉ cần chạy **2 lệnh sau** trong Terminal của VS Code để tự tạo môi trường ảo và cài thư viện **`customtkinter`**:

```powershell
# 1. Tạo môi trường ảo tên là .venv
python -m venv .venv

# 2. Cài đặt thư viện giao diện CustomTkinter vào trong .venv
.\.venv\Scripts\python.exe -m pip install customtkinter
```

> **💡 Mẹo chọn Python trong VS Code:**  
> Nhấn `Ctrl + Shift + P` $\rightarrow$ gõ **`Python: Select Interpreter`** $\rightarrow$ chọn dòng có chữ **`.\.venv\Scripts\python.exe`**. Từ lúc này, mỗi khi bạn bấm nút Run (`▷`) ở góc phải trên cùng của VS Code, nó sẽ tự động dùng đúng môi trường `.venv`!

---

## BƯỚC 4: CẤU HÌNH TƯỜNG LỬA WINDOWS (ĐỂ 2 MÁY KHÁC NHAU NHÌN THẤY NHAU)

Theo Mục 9 (Hints) trong đề bài của thầy: *"Allow Python through the Windows Firewall, or broadcasts will not be received."*
* Lần đầu tiên bạn chạy chương trình, Windows sẽ hiện một bảng **Windows Security Alert** hỏi có cho phép `python.exe` truy cập mạng không:
  * **Bắt buộc tích chọn CẢ 2 Ô:** `[x] Private networks` và `[x] Public networks` (vì Wi-Fi ở trường học thường bị tính là Public network).
  * Sau đó bấm **`Allow access`**.

---

## BƯỚC 5: CHẠY THỬ NGHIỆM XEM ĐÃ THÀNH CÔNG CHƯA!

Mở Terminal trong VS Code (`` Ctrl + ` ``) và thử các chế độ chạy sau:

### 1. Chạy thử riêng phần việc của từng thành viên:
* **Nếu bạn là Thành viên A (Test mạng):**
  ```powershell
  .\.venv\Scripts\python.exe member_a_network.py --name Quan --port 5001
  ```
* **Nếu bạn là Thành viên B (Test logic 10s timeout & unread):**
  ```powershell
  .\.venv\Scripts\python.exe member_b_logic.py
  ```
* **Nếu bạn là Thành viên C (Test giao diện với 3 người bạn ảo tự trả lời):**
  ```powershell
  .\.venv\Scripts\python.exe member_c_gui.py
  ```

### 2. Chạy thử ứng dụng hoàn chỉnh (Mở 2–3 cửa sổ chat thật với nhau trên 1 máy):
Bấm dấu **`+`** ở góc phải khung Terminal của VS Code để mở 2 cửa sổ Terminal:
* **Tại Terminal 1 (Tài khoản Quân - Cổng 5001):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001
  ```
* **Tại Terminal 2 (Tài khoản Minh - Cổng 5002):**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Minh --port 5002
  ```
* **Nếu muốn chạy ở chế độ màn hình đen Console (`--cli`) chuẩn Mục 4.2 của thầy:**
  ```powershell
  .\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001 --cli
  ```
