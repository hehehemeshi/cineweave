"""Stitches the new ending from Qwen's drafts (write4_out.jsonl) into prose/, tale.md and tale.vi.md; logs which draft each sentence is nearest to."""
import json,re,difflib
from pathlib import Path
R=Path(__file__).resolve().parent.parent
NEW={"s3-3/u5":["There was grey ash on the red coal, the first that it had ever had.",'"It never did that before," said Corin.','"It is a coal like any other now," said Maud. "Somebody will have to feed it." And she broke a dry twig from the thorn, and laid it on.'],
"s3-4/u1":["And a year had passed away, and here was the Longest Night once more.",
"The lanterns were lit upon the poles that stood all round the green of Marlhope. Behind the board of the stall stood Maud, selling loaves and cakes; and Corin worked beside her. He had flour to his elbows, and there was no button at the top of his grey coat.",
"Then came the folk of the Evenland up the lane, two by two; and foremost of them went Sunnifa, looking very severe. She came to the stall, and took from a pouch a round horn button, and laid it on the board.",
'"A loaf, baker," said Sunnifa.',"Corin put a loaf into her hands that was steaming warm.",
'"It is even," they said, both of them together. And for a while neither let go of the loaf.'],
"s3-4/u2":["The people in grey went on their way over the green; and one had been left behind. She was a little girl, and she wore a grey hood. And there was not anyone holding her hand, as there is always someone holding children's hands when they are going to the market. She stood looking at a bun that lay upon the board.",
"Maud saw her looking, and took up the bun, and put it into both the child's hands.",'"What does it cost?" said the child.',
'Maud\'s mouth opened to speak, and then shut again; for the word "Nothing" was already on her tongue. Once that word had come through her lips at the very same place where she now stood. And she looked at Corin, and saw his face suddenly become white as a blossom in the spring. And he said nothing, but his eyes were still upon her.'],
"s3-4/u3":['"A song," said Maud.',"The child thought for a moment. And then she whistled two notes, and looked at Maud, and waited for the answer. And Maud answered her with three.",
"The little girl laughed, because they were the wrong notes.",'"It is even," said Maud.','"It is even," said the little girl, and bit into the bun.',"And Corin took hold of the edge of the board with both his floury hands."],
"s3-5/u1":["It was Yule morning, and the grey light before sunrise. Maud and Corin stood at the thorn hedge with old Tibb. Far down the last field the people in grey went through the gap, two by two, and Sunnifa counted them with the cord in her hands.",
"Last of all came the child, walking by herself, half of a bun in her hand, and nothing else. She stopped at the edge of the gap, close by the two old hand prints, and laid her own small hand in the small one; and it fitted like a glove that she knew.",
"Nobody breathed at the thorn hedge. Old Tibb had pulled off his mitten, and was holding his bare hand out before him, flat.",
"Then the child put out her hand to the gap; and her hand went straight into the air."],
"s3-5/u2":["The little girl ran in like a swallow. Sunnifa tied two knots in the cord, and drew them close together, and the gap was gone.",
'"Fifty years I have stood here," said Tibb, "in case there should be another."',"He looked at his bare hand, and drew on his mitten again.",'"I am hungry," he said.',
"Then he turned his back on the Wall and went up the lane, and Maud and Corin followed him to breakfast.",
"And the hedge stood alone in the first light of the morning, for the first time in fifty years; for there was nobody lost."]}
VI={"s3-3/u5":["Trên hòn than đỏ có một lớp tro xám, lớp tro đầu tiên của nó từ trước đến nay.","“Trước giờ nó chưa thế bao giờ,” Corin nói.","“Giờ nó là một hòn than như mọi hòn than khác,” Maud nói. “Rồi phải có người tiếp củi cho nó.” Và nàng bẻ một cành gai khô trên hàng rào, đặt lên hòn than."],
"s3-4/u1":["Rồi một năm trôi qua, và Đêm Dài Nhất lại về.",
"Những ngọn đèn lồng đã thắp trên các cây cột quanh bãi chợ Marlhope. Sau tấm ván của quầy hàng, Maud đứng bán bánh mì và bánh ngọt; và Corin làm việc bên cạnh nàng. Bột dính đến tận khuỷu tay chàng, và trên cùng tấm áo xám của chàng không có chiếc cúc nào.",
"Rồi người Evenland đi lên theo con đường làng, từng đôi một; và đi đầu là Sunnifa, vẻ mặt rất nghiêm. Chị đến bên quầy, lấy trong túi ra một chiếc cúc sừng tròn, đặt lên tấm ván.",
"“Một ổ bánh, anh thợ bánh,” Sunnifa nói.","Và Corin đặt vào tay chị một ổ bánh còn bốc hơi nóng.","“Thế là sòng phẳng,” hai chị em cùng nói. Và một lúc lâu, chẳng ai chịu buông ổ bánh ra."],
"s3-4/u2":["Rồi những người áo xám đi tiếp qua bãi chợ; và có một người bị bỏ lại. Đó là một cô bé con, đội mũ trùm xám. Và chẳng có ai nắm tay cô bé, như người ta vẫn luôn nắm tay trẻ con khi đi chợ. Cô bé đứng nhìn một cái bánh ngọt nằm trên tấm ván.",
"Maud thấy cô bé nhìn, liền cầm cái bánh lên, đặt vào cả hai bàn tay nó.","“Phải trả gì ạ?” đứa bé hỏi.",
"Maud mở miệng định nói, rồi lại ngậm miệng; vì mấy tiếng “Không gì cả” đã ở sẵn đầu lưỡi. Đã có một lần, lời ấy bật ra khỏi môi nàng, ở đúng chỗ nàng đang đứng đây. Nàng nhìn Corin, và thấy mặt chàng bỗng trắng như một đóa hoa mùa xuân. Chàng không nói gì, nhưng mắt chàng vẫn không rời nàng."],
"s3-4/u3":["“Một bài hát,” Maud nói.","Đứa bé nghĩ một lát. Rồi nó huýt hai nốt, nhìn Maud, và đợi tiếng đáp. Và Maud đáp lại bằng ba nốt.","Cô bé bật cười, vì mấy nốt ấy sai bét.","“Thế là sòng phẳng,” Maud nói.","“Thế là sòng phẳng,” cô bé nói, rồi cắn một miếng bánh.","Và Corin bám lấy mép tấm ván bằng cả hai bàn tay đầy bột."],
"s3-5/u1":["Sáng Yule, trong ánh sáng xám trước lúc mặt trời mọc. Maud và Corin đứng bên hàng rào gai cùng lão Tibb. Xa tít dưới cánh đồng cuối, những người áo xám đi qua khe cửa, từng đôi một, và Sunnifa đếm họ, sợi dây trong tay.",
"Sau cùng là đứa bé, đi một mình, trên tay có nửa cái bánh ngọt, ngoài ra chẳng có gì. Nó dừng lại ở mép khe cửa, sát bên hai dấu tay cũ, và đặt bàn tay nhỏ của mình vào dấu tay nhỏ; và bàn tay vừa khít, như xỏ vào một chiếc găng quen.",
"Bên hàng rào gai, chẳng ai dám thở. Lão Tibb đã tháo găng, và đang chìa bàn tay trần ra trước mặt, xòe phẳng.","Rồi đứa bé đưa tay về phía khe cửa; và bàn tay nó đi thẳng vào khoảng không."],
"s3-5/u2":["Cô bé chạy vụt vào như một con én. Sunnifa thắt hai cái nút trên sợi dây, kéo chúng sát lại bên nhau, và khe cửa biến mất.","“Năm mươi năm lão đứng ở đây,” Tibb nói, “phòng khi lại có thêm một đứa nữa.”","Lão nhìn bàn tay trần của mình, rồi xỏ găng vào.","“Lão đói rồi,” lão nói.","Và lão quay lưng lại Bức Tường, đi lên con đường làng; Maud và Corin theo sau lão về ăn sáng.","Và hàng rào đứng một mình trong ánh sáng đầu tiên của buổi sớm, lần đầu tiên sau năm mươi năm; vì chẳng còn ai bị lạc."]}
D=[json.loads(l) for l in open(R/"write4_out.jsonl")]; K=next(k for k in("text","draft","output") if k in D[0])
sp=lambda t:[s for s in re.split(r'(?<=[.?!"])\s+(?=["A-Z])',t.replace("\n"," ")) if s.strip()]
low=0; log=[]
for u,ps in NEW.items():
    assert len(ps)==len(VI[u]),u
    for p in ps:
        for s in sp(p):
            b=max(((difflib.SequenceMatcher(None,s.lower(),x.lower()).ratio(),d["k"],x) for d in D if d["id"]==u for x in sp(d[K])),default=(0,0,""))
            log.append({"unit":u,"sentence":s,"draft":b[1],"near":round(b[0],2),"was":b[2] if b[0]<1 else ""})
json.dump(log,open(R/"mend3/stitch_log.json","w"),ensure_ascii=False,indent=1)
for x in log:
    if x["near"]<.8: print(x["near"],x["draft"],"|",x["sentence"],"<<",x["was"][:150])
print(len(log),"sentences;",sum(x["near"]>=.8 for x in log),"within 0.8 of a draft sentence")
def tail(t,mark,add):
    i=t.index(mark); return t[:i].rstrip()+" "+add
s33,e33="There is grey ash" ,None
p=R/"prose/s3-3.txt"; t=p.read_text(); m="There was grey ash on the red coal"
if "It never did that before" not in t: p.write_text(tail(t,m,"\n\n".join(NEW["s3-3/u5"]))+"\n")
for s in("s3-4","s3-5"): (R/f"prose/{s}.txt").write_text("\n\n".join(q for u in NEW if u.startswith(s) for q in NEW[u])+"\n")
SEP="\n\n\n"
for f,T,m in(("tale","mend3/tale-before.md",m),("tale.vi","mend3/tale-before.vi.md","Trên hòn than đỏ có một lớp tro xám")):
    src=NEW if f=="tale" else VI; t=(R/T).read_text(); assert t.count(m)==1
    sep=SEP if SEP in t else None; print(f,"scene separator found:",bool(sep))
    out=tail(t,m,"\n\n".join(src["s3-3/u5"]))
    for s in("s3-4","s3-5"): out+=SEP+"\n\n".join(q for u in src if u.startswith(s) for q in src[u])
    (R/f"{f}.md").write_text(out+"\n"); print(f,len(out.split()),"words",len([x for x in out.split("\n\n") if x.strip()]),"paragraphs")
