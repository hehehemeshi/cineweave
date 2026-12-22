# Đồ án CineWeave

Thư mục này gồm hai phần:

```
do-an-cineweave/
├── cineweave/      ← mã nguồn chính của dự án (chạy được), kèm memory, dữ liệu lần chạy mẫu, tài liệu, test
│   └── README.md   ← cách cài đặt và sử dụng
└── outputs/        ← kết quả lần chạy mẫu "The Thirtieth Morning" (2026-12-17)
    ├── bao-cao-thuc-nghiem.html   ← báo cáo thực nghiệm, mở bằng trình duyệt
    ├── the-thirtieth-morning/     ← gói kết quả: truyện, storyboard, video script, gói dựng video (07-san-xuat)
    └── the-elder-cup-truyen-goc.md ← truyện trước đó, dùng làm mốc so sánh mù A/B
```

Nên đọc theo thứ tự:
1. `outputs/bao-cao-thuc-nghiem.html`: kết quả và phần Eval.
2. `cineweave/README.md`: cách dùng.
3. `cineweave/docs/QUY-TRINH.md`: chi tiết 35 bước của quy trình.
4. `cineweave/docs/worldbuilding-memory-catalog.md`: mọi thành phần memory dựng thế giới đã brainstorm và tình trạng của từng thành phần.

## Final project (DDM501.22 · Group 2)

Ngoài hai phần trên, repo còn có các phần bổ sung sau:

```
cineweave/observability/   ← Langfuse v2 (docker-compose), replay_run.py, live_eval.py, README hướng dẫn
cineweave/authormem/tracing.py ← client Langfuse chỉ dùng thư viện chuẩn, gắn vào pipeline run / spend
slides_work/               ← slide cuối kỳ CineWeave_G2_Final.pptx / .pdf (28 slide)
                              script thuyết trình CineWeave_G2_Presentation_Script.docx / .md
                              biểu đồ (img/), ảnh chụp Langfuse (lf/), build_deck.py + deck.json, metrics.json
```

Cách chạy Langfuse và gửi trace lên: xem `cineweave/observability/README.md`.
