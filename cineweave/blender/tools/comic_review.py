"""Sổ duyệt hình: chỉ hình đã được soát tận mắt ở cỡ lớn mới được vào phim.

Soát gì: đếm tay, chân, ngón; tay nào cũng lần được về đúng một vai; không vật lạ, không mảng giấy sót, không chỗ bị cắt cụt; mặt
và nét vẽ khớp với các bản khác của nhân vật. Hình đạt thì ghi vào art/comic/reviewed.json kèm mã băm của file; sửa hay cắt lại
hình là mã đổi, phải soát lại. render_flat.py không render phim khi cảnh còn dùng hình chưa duyệt (xem thử --still thì chỉ báo).

    python tools/comic_review.py --todo                      # các hình cắt chưa duyệt
    python tools/comic_review.py --sheet bảng.png tên ...    # đặt hình cạnh nhau trên nền hồng (thấy ngay giấy sót), cao 1100 px
    python tools/comic_review.py --ok tên ...                # đã soát, đạt
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CUT = HERE / "art" / "comic" / "ch"
BOOK = HERE / "art" / "comic" / "reviewed.json"


def code(path):
    return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:16]


def unreviewed(paths):
    """Những hình trong paths chưa duyệt, hoặc đã đổi sau khi duyệt."""
    book = json.loads(BOOK.read_text()) if BOOK.exists() else {}
    return sorted({Path(p).stem for p in paths if book.get(Path(p).stem) != code(p)})


def main():
    how, *names = sys.argv[1:] or ["--todo"]
    if how == "--todo":
        print("\n".join(unreviewed(CUT.glob("*.png"))) or "đã duyệt hết")
    elif how == "--ok":
        book = json.loads(BOOK.read_text()) if BOOK.exists() else {}
        book.update({n: code(CUT / f"{n}.png") for n in names})
        BOOK.write_text(json.dumps(book, indent=0, sort_keys=True) + "\n")
        print(len(names), "hình đã ghi vào sổ duyệt")
    elif how == "--sheet":
        from PIL import Image
        out, *names = names
        ims = [Image.open(CUT / f"{n}.png").convert("RGBA") for n in names]
        ims = [im.resize((round(im.width * 1100 / im.height), 1100), Image.LANCZOS) for im in ims]
        sheet = Image.new("RGB", (sum(im.width + 12 for im in ims), 1100), (255, 0, 255))
        x = 0
        for im in ims:
            sheet.paste(im, (x, 0), im)
            x += im.width + 12
        sheet.save(out)


if __name__ == "__main__":
    main()
