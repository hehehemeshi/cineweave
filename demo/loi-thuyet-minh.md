# Demo CineWeave trên Langfuse (trình duyệt)

Langfuse chạy trên GitHub Codespaces, mở ở http://localhost:3300. Tài khoản đăng nhập ghi trong `cineweave/observability/README.md`.

## Trước khi quay

1. Nếu `localhost:3300` không mở được: chạy `gh codespace ports forward 3300:3300 -c cineweave-langfuse-qv6rp4vggqpjhwjw` và để cửa sổ đó mở.
2. Nếu Langfuse vẫn không trả lời (máy ảo vừa bật lại): `gh codespace ssh -c cineweave-langfuse-qv6rp4vggqpjhwjw -- docker start cineweave-langfuse-langfuse-db-1 cineweave-langfuse-langfuse-1`
3. Đăng nhập sẵn. Ở trang Traces, đổi bộ lọc thời gian từ **24 hours** sang **7 days** (sau ngày 24/12 thì chọn **1 month**), nếu không sẽ không thấy dữ liệu truyện mẫu.
4. Đóng ô "Star Langfuse" ở góc trái cho gọn màn hình.

## Luồng quay

| # | Thao tác | Lời nói |
|---|---|---|
| 1 | Mở **Tracing → Traces** | Mỗi lần CineWeave chạy đều được ghi lại trong Langfuse. Đây là lần chạy truyện mẫu "The Thirtieth Morning", được nạp lại từ dữ liệu ngày 17/12. |
| 2 | Gõ `pipeline` vào ô tìm kiếm, Enter, mở `pipeline:elder-thirty` (trace này nằm ở trang 2 nếu không tìm) | Pipeline có 9 giai đoạn, từ dựng thế giới, viết kịch bản tới lời dẫn. Tổng cộng khoảng 2,49 triệu token Claude. |
| 3 | Ở cây bên phải, bấm `cd_outline`, rồi `cd_outline #2` | Creative Director trả dàn ý về với 6 yêu cầu sửa. Story Architect sửa xong thì vòng 2 được duyệt, còn 0 yêu cầu. Mỗi lần gọi agent đều xem được brief, kết quả và số token. |
| 4 | Về Traces, tìm `writer:s3-3/u4` và mở | Qwen viết 8 bản nháp cho mỗi đoạn, sau đó agent Picker chọn một bản và ghi lại các lỗi. |
| 5 | Mở PowerShell, chạy `demo\chay-live.ps1` | Giờ tôi chạy trực tiếp năm bước code của pipeline và bộ đánh giá tự động. |
| 6 | Tải lại trang Traces, mở `pipeline.run` mới nhất | Trace mới hiện lên ngay, mỗi bước là một span: storyboard, video, báo cáo, đóng gói. |
| 7 | Mở `eval:elder-thirty` mới nhất | Năm bộ kiểm chạy lại trên dữ liệu hiện tại: 0 lỗi schema, 0 lỗi logic, 2 cảnh báo, độ phủ điện ảnh thấp nhất 94%. |
| 8 | Mở **Scores** | Toàn bộ điểm nằm ở một chỗ, nên so sánh được giữa các lần chạy. |

Lệnh ở bước 5: `powershell -ExecutionPolicy Bypass -File D:\_PARA\Claude\projects\MCPs\Cineweave\demo\chay-live.ps1`

Lưu ý: hai lần chạy trong cùng một phút sẽ gộp vào một trace `pipeline.run`, nên cách nhau ít nhất một phút.

## Nói cho đúng

- Phần agent và Qwen là dữ liệu nạp lại, không chạy trực tiếp. Một số mốc thời gian là ước lượng.
- Đừng đọc số Traces ở trang Sessions: nó hiện 214, còn số thật là 54 trước lần chạy mới nhất.
- Hầu hết brief của agent, kể cả `cd_outline` ở bước 3, có dòng đầu chứa đường dẫn máy cá nhân của một người trong nhóm (`/Users/...`). Nếu không muốn lộ, làm mờ phần Input khi dựng, hoặc chỉ quay cây bên phải và điểm số.
- Chi phí hiện 0 USD vì sổ ghi chỉ có tổng token.

## Quay xong

Tắt máy ảo để không tốn giờ free: `gh codespace stop -c cineweave-langfuse-qv6rp4vggqpjhwjw`
