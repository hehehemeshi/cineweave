# Lượt viết 1 cho thế giới `unpaid-loaf-2` (chạy 1 lần)

1. Trên Google Drive, tải `write1_in.jsonl` (cùng thư mục với file này) vào đúng chỗ: `My Drive/author-memory/runs/morris-qwen3-14b-v4/jobs/unpaid-loaf-2/write1_in.jsonl` (tạo thư mục nếu chưa có; KHÔNG để ở `My Drive/author-memory/jobs/`). Adapter mà job ghi trong trường `lora` phải có trên Drive; với writer của lần chạy này (Lord Dunsany) đó là `My Drive/author-memory/runs/dunsany-qwen3-14b-v2-unit/lora_unit/adapter_model.safetensors`.
2. Trên Colab: chọn **File → Upload notebook** → `qwen_writer.ipynb`. GPU nào cũng được (L4, A100, G4). Chọn **Runtime → Run all**.
   - Nếu phiên bị ngắt, Run all lại là chạy tiếp từ chỗ dừng.
3. Tải `jobs/unpaid-loaf-2/write1_out.jsonl` về thư mục `runs/pipe-unpaid-loaf-2/` trên Mac, rồi báo Claude.
