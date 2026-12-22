# Kết nối Claude với Colab và Kaggle để train writer

Tài liệu này mô tả cách một phiên Claude Code trên cloud hỗ trợ train writer (ví dụ writer Dunsany). Viết ngày 2026-12-22; chưa đường nào được chạy thật.

## Tóm tắt

| | Kaggle | Colab |
|---|---|---|
| Claude tự làm được | Tải dữ liệu lên, đẩy notebook, bấm chạy, theo dõi, tải kết quả về (qua API của Kaggle) | Tải dữ liệu lên Drive và đọc kết quả từ Drive (qua connector Google Drive) |
| Bạn phải làm | Lưu khóa API một lần; bật xác minh số điện thoại để notebook có Internet | Mở notebook, chọn GPU, bấm Run all |
| GPU | T4 x2 hoặc P100, 16 GB; miễn phí khoảng 30 giờ mỗi tuần, mỗi phiên tối đa 12 giờ | L4 24 GB, A100 40 GB, G4 96 GB (trả tiền) |
| Hợp với Qwen3-14B | **Chưa chắc**: notebook mới có nhánh 16 GB (4-bit, cửa sổ 3072 token) nhưng chưa chạy thử; có thể hết bộ nhớ | Đã chạy với Morris |

Đề xuất: dùng Kaggle để Claude tự chạy thử đầu-cuối; nếu 16 GB không đủ cho 14B thì train thật trên Colab L4 hoặc A100, Claude lo phần dữ liệu và chấm điểm.

## Đường 1: Kaggle (Claude tự chạy)

Chuẩn bị một lần (bạn làm):
1. Tài khoản Kaggle đã xác minh số điện thoại (bắt buộc để notebook bật Internet và GPU).
2. Trong phiên Claude, khi Claude hiện thẻ xin khóa cho máy chủ `www.kaggle.com`, dán khóa API của Kaggle vào thẻ đó. Không dán khóa vào khung chat và không ghi vào repo.
3. Cho Claude biết tên tài khoản Kaggle.

Các bước Claude chạy (từ thư mục có `memory.py`):

```bash
pip install kaggle
```

```bash
python3 scripts/kaggle_prepare.py <tên tài khoản>
```

```bash
kaggle datasets create -p kaggle/dunsany-data
```

```bash
kaggle kernels push -p kaggle/dunsany-train
```

```bash
kaggle kernels status <tên tài khoản>/dunsany-train
```

```bash
kaggle kernels output <tên tài khoản>/dunsany-train -p runs-kaggle/dunsany
```

- `kaggle_prepare.py` tạo hai thư mục trong `kaggle/` (không commit): dữ liệu (5 file của `data/rehearsal-dunsany/`) và notebook train bản Kaggle, sinh từ `colab/make_notebook.py ... kaggle:<tên bộ dữ liệu>`.
- Bộ dữ liệu tạo ra là **riêng tư**. Notebook cũng riêng tư.
- Bản Kaggle khác bản Colab ở ba chỗ: đọc dữ liệu từ `/kaggle/input/`, ghi kết quả vào `/kaggle/working/`, và bỏ bước xuất GGUF (ổ `/kaggle/working` chỉ có 20 GB).
- Kết quả cần giữ: `runs/dunsany-qwen3-14b/lora_pairs/`, các file `loss_*.json`, `write_base.jsonl`, `write_tuned.jsonl`. Sau khi tải về, chép `lora_pairs` lên Drive ở `author-memory/runs/dunsany-qwen3-14b/` để notebook viết văn dùng được.
- Phiên Kaggle không chạy tiếp từ checkpoint của lần trước (ổ làm việc bị xóa khi phiên mới bắt đầu). Nếu hết 12 giờ giữa chừng thì phải chạy lại.

## Đường 2: Colab (bạn bấm chạy, Claude lo dữ liệu và kết quả)

Colab không có API để chạy notebook từ xa, nên bước bấm chạy là của bạn.

Cách gọn nhất: `python3 scripts/bundle_notebook.py colab/train_writer_dunsany_g4.ipynb data/rehearsal-dunsany dunsany <file ra>` đóng gói dữ liệu vào một notebook; mở file đó trên Colab rồi Run all, bỏ qua bước 1. Drive nên còn trống khoảng 12 GB (ước tính, do giữ checkpoint).

Notebook đóng gói (`colab/train_dunsany_colab.ipynb`) tự commit kết quả đọc được (cấu hình, loss, văn viết thử) vào `cineweave/runs/<tên lượt>/` sau mỗi bước, nếu Colab có secret `GITHUB_TOKEN` (fine-grained, chỉ repo này, quyền Contents: Read and write). Không dùng token cũng được: ô cuối đóng gói kết quả vào phần in ra, rồi File → Save a copy in GitHub (dùng đăng nhập GitHub của Colab); đọc lại bằng `python3 scripts/bundle_notebook.py unpack <notebook> <thư mục>`. Adapter quá 100 MB nên chỉ nằm trên Drive. Không dán token vào ô code hay khung chat.

1. Claude tải 5 file của `data/rehearsal-dunsany/` lên Drive, thư mục `author-memory/dunsany/` (qua connector Google Drive; cần bạn đồng ý lúc đó).
2. Bạn mở `colab/train_writer_dunsany_g4.ipynb` trên Colab, chọn L4 hoặc A100, bấm Run all. Notebook ghi mọi thứ về Drive và chạy tiếp được nếu phiên bị ngắt.
3. Claude đọc `author-memory/runs/dunsany-qwen3-14b/` trên Drive (`config.json`, `loss_*.json`, `write_tuned.jsonl`), rồi chấm bằng `scripts/score_rehearsal.py` so với `data/rehearsal-dunsany/heldout_reference.jsonl`.

Lưu ý: connector Drive đọc được file văn bản và JSON; file adapter (`.safetensors`) chỉ cần nằm trên Drive, Claude không cần tải về.

## Sau khi train (cả hai đường)

1. So loss trên tập val qua từng epoch: giảm rồi đi ngang là tốt; tăng lại là học thuộc.
2. Chấm 10 thẻ held-out: Delta so với văn Dunsany thật, tỉ lệ chép nguyên văn, so với bản viết trước khi train (`write_base.jsonl`).
3. Bạn đọc mù vài đoạn. Chỉ khi các bước này đạt mới dựng world cho writer này.
