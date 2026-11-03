** Nhấn tổ hợp phím **`Ctrl + Shift + V`** để mở chế độ xem Markdown trực quan!
# 📅 TÀI LIỆU 03: QUY TRÌNH THỰC HIỆN MỖI NGÀY TRƯỚC & SAU KHI CODE
*(Cẩm nang bắt buộc cho cả 3 thành viên A, B, C để làm việc nhóm không bao giờ bị mất code hay xung đột Git)*

---

## SƠ ĐỒ TÓM TẮT 3 BƯỚC MỖI NGÀY

```text
+-----------------------------------------------------------------------+
| 🟢 BƯỚC 1: TRƯỚC KHI CODE (Tốn 30 giây)                                |
|    1. Mở VS Code -> Mở Terminal (Ctrl + `)                            |
|    2. Gõ: git pull   (Kéo code mới nhất của các bạn khác về máy mình) |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
| 🟡 BƯỚC 2: TRONG KHI CODE                                             |
|    - Bạn A chỉ sửa trong: member_a_network.py                         |
|    - Bạn B chỉ sửa trong: member_b_logic.py                           |
|    - Bạn C chỉ sửa trong: member_c_gui.py                             |
|    - Chạy test riêng file của mình xem có lỗi cú pháp nào không!      |
+-----------------------------------------------------------------------+
                                   |
                                   v
+-----------------------------------------------------------------------+
| 🔵 BƯỚC 3: SAU KHI CODE XONG (Tốn 30 giây)                            |
|    1. Gõ: git add <ten_file_cua_minh>                                 |
|    2. Gõ: git commit -m "Mô tả ngắn gọn việc vừa làm"                  |
|    3. Gõ: git push   (Đẩy code lên GitHub cho cả nhóm)                |
+-----------------------------------------------------------------------+
```

---

## CHI TIẾT TỪNG BƯỚC THỰC HIỆN

### 🟢 BƯỚC 1: VIỆC PHẢI LÀM ĐẦU TIÊN KHI VỪA MỞ MÁY (TRƯỚC KHI CODE)

**Tại sao bước này quan trọng số 1?**  
Tối hôm qua có thể bạn cùng nhóm đã đẩy code mới lên GitHub. Nếu bạn không kéo về trước mà cứ thế ngồi code, lúc đẩy lên sẽ bị lệch phiên bản.

1. Mở VS Code, mở Terminal (`` Ctrl + ` ``).
2. Kiểm tra xem mình có đang sửa dở file nào từ hôm trước không:
   ```powershell
   git status
   ```
3. Kéo bản cập nhật mới nhất từ GitHub về máy:
   ```powershell
   git pull
   ```
   *(Khi thấy dòng chữ `Already up to date.` hoặc danh sách các file được cập nhật là bạn đã sẵn sàng bắt đầu code!)*

---

### 🟡 BƯỚC 2: TRONG KHI NGỒI CODE & HỌC BÀI

1. **Nguyên tắc "Ai làm nhà nấy":**
   * **Thành viên A:** Chỉ chỉnh sửa, thêm hàm trong [member_a_network.py](file:///d:/MMT/SOCKET/member_a_network.py).
   * **Thành viên B:** Chỉ chỉnh sửa, thêm hàm trong [member_b_logic.py](file:///d:/MMT/SOCKET/member_b_logic.py).
   * **Thành viên C:** Chỉ chỉnh sửa, thêm hàm trong [member_c_gui.py](file:///d:/MMT/SOCKET/member_c_gui.py).
   * *(Nếu cần sửa file chung `shared_models.py` hoặc `lanchat.py`, hãy nhắn 1 câu vào nhóm chat Zalo/Discord của nhóm trước khi sửa).*

2. **Luôn chạy thử file của mình trước khi lưu lên GitHub:**
   * **Bạn A chạy:** `.\.venv\Scripts\python.exe member_a_network.py --name Quan --port 5001`
   * **Bạn B chạy:** `.\.venv\Scripts\python.exe member_b_logic.py`
   * **Bạn C chạy:** `.\.venv\Scripts\python.exe member_c_gui.py`
   * **Chạy thử ghép tổng:** `.\.venv\Scripts\python.exe lanchat.py --name Quan --port 5001`

---

### 🔵 BƯỚC 3: SAU KHI CODE XONG (ĐẨY LÊN GITHUB)

Khi đã kiểm tra code chạy ngon lành, không báo lỗi đỏ (`SyntaxError`, `IndentationError`), bạn đẩy code lên GitHub bằng **1 trong 2 cách** sau:

#### Cách A: Gõ 4 lệnh trong Terminal (Nhanh & Chắc chắn nhất)
* **Nếu bạn là Thành viên A:**
  ```powershell
  git pull
  git add member_a_network.py
  git commit -m "A: Cap nhat xu ly goi tin mạng UDP/TCP"
  git push
  ```
* **Nếu bạn là Thành viên B:**
  ```powershell
  git pull
  git add member_b_logic.py
  git commit -m "B: Cap nhat logic quan ly phien chat va unread"
  git push
  ```
* **Nếu bạn là Thành viên C:**
  ```powershell
  git pull
  git add member_c_gui.py
  git commit -m "C: Cap nhat giao dien CustomTkinter va xu ly lenh"
  git push
  ```

#### Cách B: Dùng chuột trực tiếp trên VS Code (Không cần nhớ lệnh)
1. Bấm vào biểu tượng **Source Control** ở thanh bên trái của VS Code (hình nhánh cây 3 chấm tròn, hoặc nhấn `Ctrl + Shift + G`).
2. Ở mục **Changes**, rê chuột vào đúng tên file của bạn (VD: `member_a_network.py`) $\rightarrow$ bấm dấu **`+`** (*Stage Changes*).
3. Nhập ghi chú vào ô **Message** ở phía trên (VD: `A: Them ham kiem tra goi tin`).
4. Bấm nút xanh **`Commit`**.
5. Bấm nút **`Sync Changes`** (nút này sẽ tự động chạy cả `git pull` và `git push` cho bạn!).

---

## ⚠️ 3 ĐIỀU CẤM KỴ ĐỂ KHÔNG BAO GIỜ GÂY LỖI CHO NHÓM
1. **Không bao giờ đẩy code đang bị lỗi cú pháp (`SyntaxError`) lên GitHub:** Vì khi bạn đẩy code lỗi cú pháp lên, 2 bạn kia gõ `git pull` về sẽ không chạy được `lanchat.py` nữa.
2. **Không tự ý sửa vào file của thành viên khác** rồi bấm `git add .` (vì sẽ gây đụng độ Merge Conflict với máy của bạn đó).
3. **Không xóa thư mục `.gitignore`:** Vì nếu xóa `.gitignore`, Git sẽ đẩy hàng nghìn file trong `.venv` lên làm treo kho chứa GitHub.
