"""Thư viện tiếng động của phim: assets/sounds/*.ogg, cắt từ các bản thu CC0 (phạm vi công cộng) trong bộ FSD50K.

    python -I tools/sounds.py <thư mục chứa bản thu> [--fetch]      # dựng lại assets/sounds (mặc định đã có sẵn, không cần chạy)

--fetch tải những bản thu còn thiếu. Nguồn, tác giả từng tệp: assets/sounds/NGUON.md. Tiếng không có bản thu hợp thì tổng hợp ở tools/sfx.py."""
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfiltfilt

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "assets/sounds"
SR = 44100
# tên: (mã bản thu, từ giây, đến giây, tốc độ (<1 trầm hơn), lọc thấp Hz, lọc cao Hz). Tên bắt đầu bằng "nen_" là tiếng nền, lặp được.
CUT = dict(
    nen_lua=("418274", 0.5, 17.5, 1, 90, 0), nen_lua2=("363092", 2, 20, 1, 180, 0), nen_duoc=("400409", 0.3, 12, 1, 90, 0), nen_than=("400900", 1, 21, 1, 200, 0),
    nen_suoi=("180731", 0.5, 18, 1, 90, 0), nen_gio=("182910", 0.5, 10.5, 1, 90, 0), nen_gio_hu=("327771", 0.5, 24, 1, 110, 0), nen_chim=("393655", 0.3, 23.3, 1, 500, 0),
    nen_chim_chieu=("431895", 0.5, 28, 1, 500, 0), nen_de=("203597", 1, 10.3, 1, 1200, 0), nen_de2=("202749", 0.5, 15.5, 1, 900, 0), nen_dam_dong=("360702", 0.2, 11, 1, 120, 3200),
    nen_ngua=("345656", 0.6, 14, 1, 60, 0), nen_doan_ngua=("23500", 0.2, 13, 1, 60, 0), nen_cho_uong=("323329", 1, 14, 1, 150, 0), nen_cho_tho=("397882", 0.3, 7.6, 0.85, 150, 0),
    nen_buoc_da=("219673", 0.2, 8, 1, 70, 0), nen_buoc_co=("335176", 0.2, 6.8, 1, 130, 0), nen_buoc_suong=("379212", 0.2, 6.3, 1, 150, 0), nen_buoc_bac=("233065", 0.2, 5.4, 1, 70, 0),
    nen_giay_kho=("95264", 0.5, 15.5, 1, 160, 0), nen_dan_bo=("157398", 2, 24, 1, 200, 0),
    ngua_hi=("149024", 0.0, 2.6, 0.95, 120, 0), ngua_hi2=("149024", 3.1, 6.8, 0.95, 120, 0), ngua_tho=("400702", 7.6, 10.2, 1, 120, 0), ngua_phi=("175356", 0.3, 5.6, 1, 60, 0),
    cu=("415153", 0.1, 5.6, 1, 200, 0), hu=("155315", 0.1, 4.4, 0.74, 120, 0), gu=("372535", 1.9, 4.0, 0.62, 60, 0), gu2=("372533", 0.0, 2.3, 0.66, 60, 0), sua=("155309", 0.05, 0.9, 0.72, 90, 0),
    sua2=("155312", 0.1, 2.9, 0.72, 90, 0), re=("118970", 0.1, 1.2, 0.8, 200, 0), re2=("118970", 1.3, 2.5, 0.8, 200, 0),
    rut_guom=("319532", 0, 2.4, 0.8, 300, 0), choang=("326841", 0, 1.3, 0.85, 200, 0), choang2=("326838", 0, 1.0, 0.85, 200, 0), xich=("263619", 0.1, 4.5, 0.85, 120, 0), xich2=("263619", 4.6, 8.4, 0.85, 120, 0), xich_roi=("386213", 0, 0.8, 0.8, 200, 0),
    cua_ket=("367052", 0.1, 3.1, 0.85, 120, 0), cua_ket2=("275471", 0.0, 4.4, 0.9, 250, 0), cua_go=("367221", 0.15, 2.8, 0.9, 50, 0), cua_nang=("406197", 0.15, 2.9, 0.85, 45, 0), khoa=("261465", 1.0, 4.6, 0.9, 150, 0),
    go_cua=("412858", 0.9, 2.2, 0.9, 80, 0), go_cua_gap=("399665", 0.7, 2.2, 0.85, 70, 0), nem=("332661", 0, 0.5, 1, 35, 0), nga=("346694", 0.2, 1.4, 0.9, 40, 0), nga2=("346692", 0.3, 1.2, 0.9, 40, 0), dam=("210897", 0.1, 0.8, 0.8, 40, 0),
    vut=("367182", 0, 0.6, 1, 60, 0), vut2=("394877", 0, 1.2, 0.8, 100, 0), got=("104008", 0.1, 1.5, 1, 200, 0), got2=("104008", 1.8, 3.0, 1, 200, 0), chat=("386223", 0, 0.8, 0.9, 80, 0), rot=("382635", 0.0, 2.6, 0.9, 150, 0),
    dat_chen=("272022", 0, 0.6, 1, 120, 0), bot=("398407", 0.1, 1.5, 1.25, 400, 0), vai=("60381", 6.8, 8.6, 1, 200, 0), vai2=("60380", 2.4, 4.0, 1, 200, 0),
    qua=("418181", 0.4, 3.1, 1, 300, 0), ga_gay=("233167", 0.4, 2.5, 1, 250, 0), ho=("395199", 0.0, 1.4, 1, 150, 0), ho2=("395199", 2.0, 4.6, 1, 150, 0), be_cuoi=("365632", 1.3, 4.9, 1, 150, 0), reo=("430046", 0, 14, 1, 120, 5000),
    hoang=("414213", 0.3, 0.95, 1, 120, 0), hoang2=("344415", 0.05, 0.6, 1, 120, 0), nac=("154427", 2.0, 5.6, 0.92, 120, 0), chuong=("426216", 0.0, 12.0, 0.8, 90, 0), chuong_gio=("375626", 0, 7.5, 1, 300, 0), chuong_gio2=("375630", 0, 11, 1, 300, 0),
    bua=("420054", 0.2, 6.5, 0.9, 80, 0))


def make(src, a, b, speed, lo, hi):
    x, sr = sf.read(src, dtype="float64", always_2d=True)
    x = x.mean(1)[int(a * sr):int(b * sr)]
    if sr != SR:
        x = resample_poly(x, SR, sr)
    if speed != 1:
        x = resample_poly(x, 100, round(100 * speed))
    pad = np.pad(x, 2000, mode="reflect") if len(x) > 4000 else np.pad(x, 2000)
    pad = sosfiltfilt(butter(3, lo, "high", fs=SR, output="sos"), pad)
    if hi:
        pad = sosfiltfilt(butter(2, hi, "low", fs=SR, output="sos"), pad)
    return pad[2000:-2000]


def main():
    raw = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {}
    for f in (raw.parent / "meta").glob("**/*_clips_info_FSD50K.json"):
        for k, v in json.loads(f.read_text()).items():
            meta[k] = (("dev" if f.name.startswith("dev") else "eval"), v)
    rows = []
    for n, (k, a, b, speed, lo, hi) in CUT.items():
        split, m = meta[k]
        assert "publicdomain/zero" in m["license"], (n, k, m["license"])
        src = raw / f"{k}.wav"
        if not src.exists() and "--fetch" in sys.argv:
            src.write_bytes(urllib.request.urlopen(f"https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/{split}/{k}.wav", timeout=60).read())
        x = make(src, a, b, speed, lo, hi)
        if n.startswith("nen_"):                                           # tiếng nền: cùng độ to trung bình, xén các cú vọt
            x /= np.sqrt((x ** 2).mean())
            x = np.tanh(x / 7) * 7 * 0.07
        else:                                                              # tiếng một lần: cùng độ to ở 0,1 giây mạnh nhất
            e = np.sqrt(np.convolve(x ** 2, np.ones(4410) / 4410, "same").max())
            x = np.tanh(x / e * 0.22)
            x[:220] *= np.linspace(0, 1, 220)
            m2 = min(3000, len(x) // 4)
            x[-m2:] *= np.linspace(1, 0, m2)
        sf.write(OUT / f"{n}.ogg", x.astype(np.float32), SR, format="OGG", subtype="VORBIS")
        rows.append(f"| {n}.ogg | [{m['title'].strip().replace('|', '/')}](https://freesound.org/s/{k}/) | {m['uploader']} |")
    (OUT / "NGUON.md").write_text("# Nguồn tiếng động\n\nMọi tệp cắt từ bản thu phát hành theo [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (phạm vi công cộng) trong bộ "
                                  "[FSD50K](https://zenodo.org/records/4060432). CC0 không bắt ghi tên; ghi ở đây để cảm ơn và để tra lại. Dựng lại bằng `tools/sounds.py`.\n\n"
                                  "| Tệp | Bản thu gốc | Người thu |\n| --- | --- | --- |\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
