# Giọng thử, trang 6 đến 9 (2026-12-23)

Sinh bằng CPU: `vieneu` 3.9.0 (v3 Turbo) với `tokenizers==0.22.2` (bản 1.0 làm hỏng), và `kokoro-onnx` 0.6.1. Nghỉ 0,45 s giữa câu, 1 s giữa trang, 2 s sau "Không gì cả".

| Giọng | Tiếng | Độ cao trung vị | Tốc độ khi nói | Dài |
|---|---|---|---|---|
| Thiện Minh (Bắc, kể chuyện), làm chậm 0,88 | Việt | 112 Hz | khoảng 220 tiếng/phút | 80 s |
| Thái Sơn (Nam, kể chuyện) | Việt | 128 Hz | 214 tiếng/phút | 81 s |
| Thanh Bình (Bắc, kể chuyện) | Việt | 164 Hz | 255 tiếng/phút | 70 s |
| bm_lewis, tốc độ 0,82 | Anh | 98 Hz | 174 từ/phút | 95 s |
| bm_george, tốc độ 0,95 | Anh | 146 Hz | 188 từ/phút | 89 s |

Chưa có người nghe: các số trên do code đo.
