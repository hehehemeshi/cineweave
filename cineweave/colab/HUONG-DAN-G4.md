# Train writer trên Colab G4: từng bước

Buổi đầu là **diễn tập với William Morris**: tác giả đã hết bản quyền, đóng vai "tác giả đã mất". Khi có truyện của bạn, chỉ cần thay các file dữ liệu, notebook giữ nguyên.

## A. Chuẩn bị (một lần, trên máy bạn)
1. Mở Google Drive trong Firefox và tạo thư mục `author-memory` ở **My Drive**.
2. Tải lên thư mục đó 3 file trong `data/rehearsal-morris/`:
   - `train_pairs.jsonl`: 63 cặp thẻ → đoạn văn từ 7 cuốn của Morris. Ở các thẻ này, một số trường tùy chọn đã bị bỏ ngẫu nhiên, để model quen với thẻ thiếu trường.
   - `val_pairs.jsonl`: 7 cặp để đo loss sau mỗi epoch. Notebook tự giữ epoch có loss thấp nhất.
   - `heldout_cards.jsonl`: 12 thẻ của cuốn *The Wood Beyond the World*, không kèm văn.

   `manifest.json` ghi lại cách dựng dữ liệu, mã băm của từng file và kết quả kiểm rò rỉ. Notebook ghi mã băm vào `config.json`, nên so hai file này là biết lượt chạy dùng đúng dữ liệu hay không.

   Các file `heldout_reference.jsonl` và `ref_*.txt` **để lại trên máy**, vì chỉ dùng lúc chấm điểm.
3. (Tùy chọn) Nếu có văn thô đầy đủ của tác giả, gộp thành một file `raw_author.txt` rồi tải lên cùng thư mục. Notebook sẽ chạy thêm bước 1 (đọc văn thô để thấm giọng).
   - Với buổi diễn tập này có thể bỏ qua bước này.
   - Nếu chạy, **không được có cuốn để riêng làm bài kiểm** trong file.

## B. Mở notebook và chọn G4
1. Vào colab.research.google.com, chọn **File → Upload notebook**, rồi chọn `colab/train_writer_g4.ipynb`.
2. Chọn **Runtime → Change runtime type → G4**, rồi bấm Save.
   - Nếu Colab báo hết G4, đợi rồi thử lại. Đừng đổi sang T4, vì model 14B ở bf16 không vừa T4.
   - **A100 cũng được.** Với A100 40 GB, notebook tự chuyển sang QLoRA: model gốc ở dạng 4-bit, batch 1 × 8, LoRA giữ nguyên. Chất lượng gần như bằng, và `config.json` ghi lại GPU cùng chế độ đã dùng. Với A100 80 GB thì chạy như G4.
   - **L4 (24 GB) cũng chạy được** theo cùng cách QLoRA, nhưng chậm hơn A100 nhiều lần, và đoạn dài nhất (4.096 token) có thể sát giới hạn bộ nhớ. Nếu báo `CUDA out of memory`, ở ô 1 hạ `MAX_SEQ = 3072` rồi chạy lại.
   - **T4 (16 GB, kể cả High-RAM) chỉ dùng để chạy thử.** High-RAM chỉ thêm RAM máy, GPU vẫn 16 GB. Muốn chạy thử thì ở ô 1 đặt `MODEL_NAME = 'unsloth/Qwen3-8B-Base'` và `RUN_NAME = 'smoke-t4'`. Notebook sẽ chạy hết các bước với model nhỏ, để bắt lỗi trước khi tốn tiền G4. Kết quả lượt này không dùng để so sánh.

## C. Chạy
1. **Ô 0:** phải thấy `RTX PRO 6000 Blackwell` và khoảng 97.000 MiB.
2. **Ô 1:** bấm cho phép Colab truy cập Drive.
   - Chỉ sửa ô này: `RUN_NAME` và `MODEL_NAME`.
   - Lượt 1: `RUN_NAME='morris-qwen3-14b'`, `MODEL_NAME='Qwen/Qwen3-14B-Base'`.
   - Lượt 2: `RUN_NAME='morris-nemo-12b'`, `MODEL_NAME='mistralai/Mistral-Nemo-Base-2407'`.
   - Nếu ô 3 báo lỗi quyền truy cập (`gated repo`, `401`): trang model trên Hugging Face bắt đồng ý điều khoản. Có hai cách:
     - đổi sang bản sao của Unsloth, chỉ thay `mistralai/` hoặc `Qwen/` bằng `unsloth/`;
     - hoặc đăng nhập Hugging Face, bấm đồng ý điều khoản, rồi thêm token vào mục **Secrets** của Colab. Không dán token thẳng vào notebook.
3. **Ô 2:** cài đặt, mất vài phút. Dòng in cuối phải có `cuda 12.8` (hoặc cao hơn) và tên GPU.
4. Các ô còn lại: chạy lần lượt, hoặc chọn **Runtime → Run all**.
   - Ô 4 cho model **chưa train** viết 12 cảnh làm mốc so sánh.
   - Ô 6 là bước train. Sau mỗi epoch, nó in loss trên tập kiểm. Loss tăng trở lại nghĩa là model bắt đầu học thuộc; notebook giữ epoch tốt nhất.
   - Ô 7 cho model **đã train** viết lại 12 cảnh đó.
   - Ô 8 nén model thành file GGUF Q6_K để chạy trên 4070 Ti Super. Bước này tự build llama.cpp, mất thêm vài phút.

Mọi kết quả nằm ở `My Drive/author-memory/runs/<RUN_NAME>/`.

**Nếu phiên bị ngắt:** mở lại notebook rồi Run all. Notebook tự bỏ qua phần đã xong, nạp lại phần đã train từ Drive, và train tiếp từ checkpoint gần nhất.

## D. Mang kết quả về và chấm
1. Tải thư mục `runs/<RUN_NAME>/` về máy (chỉ cần `write_base.jsonl` và `write_tuned.jsonl`; thư mục `gguf/` tải riêng nếu muốn chạy model).
2. Chạy lệnh chấm:
   ```
   python3 scripts/score_rehearsal.py data/rehearsal-morris <thư mục run 1> <thư mục run 2> --author Morris --others Cabell Pyle
   ```
   - **Delta:** model đã train phải gần Morris hơn model chưa train, và tốt nhất là gần Morris hơn Cabell và Pyle. Dòng `REAL held-out book` cho biết văn thật của Morris đo được bao nhiêu, dùng làm thước so.
   - **`copied`:** tỉ lệ chép nguyên văn từ văn train. Con số này phải gần 0.
3. **Đọc mù:** script tạo thư mục `blind/`. Mỗi thẻ có hai file A và B, một bài là văn thật, một bài là văn model. Đoán xem bài nào là thật rồi mới mở `blind_KEY.json`.

## E. Chạy trên 4070 Ti Super
- Mở file `.gguf` trong thư mục `gguf/` bằng LM Studio, Ollama hoặc llama.cpp.
- Lời nhắc phải đúng khuôn đã train:
  ```
  ### Scene card
  <thẻ, lấy bằng: python3 memory.py card <world> <scene> --format train --lang en --length 900>

  ### Passage
  ```
- Model 12–14B nén Q6_K chiếm khoảng 10–12 GB VRAM. Đây là ước tính, chưa đo trên máy bạn.

## Ước tính chi phí (chưa đo)
- Mỗi lượt: khoảng 1–2 giờ G4.
- Theo một bài đo của người ngoài, G4 tốn khoảng 10 compute unit mỗi giờ.
- Hãy xem lượt đầu thực tế mất bao lâu rồi điều chỉnh `EPOCHS_PAIR`.

## Writer thứ hai: Lord Dunsany (thêm 2026-12-22)

Morris giữ nguyên. Dunsany là một adapter riêng, train từ model gốc, dùng cho truyện cổ tích lãng mạn.

1. Trên Drive, tạo thư mục `author-memory/dunsany/` và tải lên 5 file trong `data/rehearsal-dunsany/`: `train_pairs.jsonl` (178 cặp), `val_pairs.jsonl` (18 cặp), `heldout_cards.jsonl` (10 thẻ của *The Book of Wonder*), `raw_author.txt` (văn thô Dunsany đã lọc, cho bước 1) và `general_pairs.jsonl` (115 cặp của tác giả khác, dạy bám thẻ). Bộ này đã lọc bằng `scripts/filter_house_fit.py`: chỉ giữ đoạn ngôi ba, không có bối cảnh hiện đại, không có các vị thần (xem `data/dunsany-books/house_fit_report.json`). Các file `heldout_reference.jsonl` và `ref_Dunsany.txt` để lại trên máy để chấm.
2. Mở `colab/train_writer_dunsany_g4.ipynb` (sinh bằng `python3 colab/make_notebook.py colab/train_writer_dunsany_g4.ipynb dunsany-qwen3-14b dunsany`), chọn GPU như mục B, rồi Run all. Kết quả nằm ở `author-memory/runs/dunsany-qwen3-14b/`, adapter là `lora_pairs/`.
3. Chạy truyện với writer này: thêm `--lora dunsany` vào lệnh `new`. Brief dựng thế giới sẽ dặn Story Architect giữ giọng Dunsany, và job viết sẽ trỏ tới bản vòng 2, `runs/dunsany-qwen3-14b-v2-unit/lora_unit` (vòng 1 là `--lora dunsany-v1`). Thư mục job trên Drive vẫn là `runs/morris-qwen3-14b-v4/jobs/<tên>/` (notebook viết đọc mọi job ở đó; mỗi phiên chỉ nạp một adapter).

Chưa làm cho Dunsany: lượt train theo unit như `v5-unit` của Morris. Vì vậy adapter này có thể bám độ dài và điểm dừng của thẻ unit kém hơn.
