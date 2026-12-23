"""The ending the user asked for: what came of it all. Mends s3-3/b16 and adds s3-4 and s3-5, a year later. Writes mend3/proposal.json."""
import json
W="worlds/unpaid-loaf-2/"; F="journey/stage-03.json"
d=json.load(open(W+F)); s33=next(x for x in d["scenes"] if x["id"]=="s3-3")
OLD="There is grey ash on the coal, the first that it has ever had; and Maud breaks a dry twig from the hedge, and lays it on."
NEW="There is grey ash on the coal, the first that it has ever had. 'It never did that before,' says Corin. 'It is a coal like any other now,' says Maud. 'Somebody will have to feed it.' She breaks a dry twig from the hedge, and lays it on."
e6=next(e for e in s33["events"] if e["id"]=="e6"); assert OLD in e6["text"]
sc=s33["script"]; assert sc[-1]["beat"]=="b16"
sc[-1]["text"]="Corin laughs, though his face is wet, and takes up the iron pot. He and Maud go up the white field together to the hedge, where old Tibb has gone ahead of them and is holding the gate. There is grey ash on the red coal, the first that it has ever had. 'It never did that before,' says Corin. 'It is a coal like any other now,' says Maud. 'Somebody will have to feed it.' She breaks a dry twig from the thorn, and lays it on."
def script(rows): return [{"beat":f"b{i}","kind":"action","text":t,"events":[e]} for i,(e,t) in enumerate(rows,1)]
s34={"id":"s3-4","place":"p_marlhope","spot":"sp_green","present":["c_maud","c_corin","c_sunnifa"],"pov":"c_maud","thread":"th_loaf",
"mood":{"c_maud":{"in":"merry and busy","out":"shaken, and glad"},"c_corin":{"in":"happy","out":"white, and then laughing"},"c_sunnifa":{"in":"stern, and longing to see him","out":"content"}},
"summary":"A year later Sunnifa buys her loaf with Corin's own button. Then a lost child of the Evenland looks at a bun, as Maud's mother did; and Maud, who once said Nothing at this board, stops, and names a price that a child can pay.",
"theme_note":"kindness is to ask what a gift will cost the one who takes it","time":"night","days_before":364,
"light":{"sources":[{"what":"lanterns on poles about the green","lit":True,"placed_at":"sp_green"},{"what":"the lantern on Maud's board","lit":True,"placed_at":"sp_green"}],"sky":"clear","moon":"none","note":"a clear frosty night, the green busy and warm with lanterns"},
"value":{"name":"the child's way home","in":"-","out":"+"},
"extras":[{"label":"people of the Evenland, trading about the green","count":20,"fate":"go home at dawn"},{"label":"a small girl of the Evenland in a grey hood","count":1,"fate":"goes home at dawn with a bun"}],
"events":[
{"id":"e1","text":"A year has gone by, and it is the Longest Night. Two stand behind the board now, and Corin has flour to his elbows. Sunnifa comes first of the people in grey, and lays his own horn button on the board, and buys a loaf. 'It is even,' they say, the brother and the sister together; and for a while neither lets go of the loaf.","changes":[{"type":"item","item":"i_button","to":"c_corin"}]},
{"id":"e2","key":True,"text":"A small girl in a grey hood has been left behind by the rest, and is looking at a bun. Maud puts it into both her hands. 'What does it cost?' says the child. Maud has the word in her mouth, that she said once before at this board; and Corin has gone white, and may not beg. 'A song,' says Maud. The child whistles two notes, and Maud answers with three. 'It is even.'","changes":[]}],
"script":script([
("e1","A year has gone by. It is the Longest Night again, and the lanterns are lit about the green of Marlhope. Two stand behind the board of the stall now. Corin has flour to his elbows, and there is no button at the top of his grey coat."),
("e1","The people in grey come up the lane two by two, and Sunnifa comes first. She lays a horn button on the board. 'A loaf, baker,' says Sunnifa. Corin puts the warm loaf into her hands."),
("e1","'It is even,' say the brother and the sister together; and for a while neither of them lets go of the loaf."),
("e2","The people in grey go on about the green. One has been left behind, a small girl in a grey hood, and nobody has hold of her hand. She is looking at a bun."),
("e2","Maud sees her look. She takes up the bun, and puts it into both the child's hands. 'What does it cost?' says the child."),
("e2","Maud has the word ready in her mouth. She said it once before, at this board, on this night. She looks at Corin. He has gone white, and he says nothing."),
("e2","'A song,' says Maud. The child thinks. Then she whistles two notes, and waits; and Maud answers her with three. The child laughs, because it is wrong."),
("e2","'It is even,' says Maud. 'It is even,' says the child, and bites the bun. Corin takes hold of the edge of the board with both his floury hands.")])}
s35={"id":"s3-5","place":"p_marlhope","spot":"sp_lastfield","present":["c_maud","c_corin","c_sunnifa","c_tibb"],"pov":"c_maud","thread":"th_loaf",
"mood":{"c_maud":{"in":"afraid for the child","out":"at peace"},"c_corin":{"in":"afraid for the child","out":"at peace"},"c_sunnifa":{"in":"counting","out":"content"},"c_tibb":{"in":"watching, as he has watched for fifty years","out":"hungry, and free to go in"}},
"summary":"At dawn the child lays her hand in the small old print, and then in the gap; and it is air. She goes home. Tibb, who has stood at the hedge for fifty years lest there should be another, goes in to his breakfast.",
"theme_note":"what was lost once by kindness is not lost again","time":"dawn","days_before":1,
"light":{"sources":[{"what":"a dim even light through the gap","lit":True,"placed_at":"sp_lastfield"},{"what":"the first light of morning","lit":True}],"sky":"clear","moon":"none","note":"grey light before sunrise, and the first gold on the hedge at the end"},
"value":{"name":"the watch at the hedge","in":"-","out":"+"},
"extras":[{"label":"people of the Evenland","count":20,"fate":"go home two by two"},{"label":"a small girl of the Evenland in a grey hood","count":1,"fate":"goes home last"}],
"events":[
{"id":"e1","key":True,"text":"It is Yule morning. Sunnifa counts her people in at the gap. Last comes the child, alone, with half a bun. She stops at the old prints, and lays her hand in the small one, and it fits. At the hedge nobody breathes. Then she puts out her hand to the gap, and it is air, and she runs in. Sunnifa ties two knots close together.","changes":[]},
{"id":"e2","text":"'Fifty years I have stood here,' says Tibb, 'in case there should be another.' He draws on his mitten. 'I am hungry,' he says, and goes up the lane; and Maud and Corin go after him. The hedge stands alone in the first light, for the first time in fifty years; for there is nobody lost.","changes":[]}],
"script":script([
("e1","It is Yule morning, and the grey light before sunrise. Maud and Corin stand at the thorn hedge beside old Tibb. Far down the last field the people in grey go in two by two, and Sunnifa counts them at the gap with the cord in her hands."),
("e1","Last of all comes the child in the grey hood, alone, with half of a bun. She stops at the edge of the gap by the two old prints, and lays her hand in the small one. It fits."),
("e1","At the hedge nobody breathes. Old Tibb has pulled off his mitten, and is holding his bare hand before him, flat. The child puts out her hand to the gap; and her hand goes into the air."),
("e1","The child runs in. Sunnifa ties two knots in the cord, and draws them close together; and the gap closes."),
("e2","'Fifty years I have stood here,' says Tibb, 'in case there should be another.' He looks at his bare hand, and draws the mitten on. 'I am hungry,' says Tibb; and he turns his back on the Wall and goes up the lane."),
("e2","Maud and Corin go up after him to breakfast. And the hedge stands alone in the first light, for the first time in fifty years; for there is nobody lost.")])}
ch=json.load(open(W+"journey/chapters.json"))["chapters"]; c=ch[2]; c["scenes"]=["s3-1","s3-2","s3-3","s3-4","s3-5"]; c["ends_on"]="A lost child goes home with a bun that was paid for with a song; and nobody has to stand at the hedge"
e6t=e6["text"].replace(OLD,NEW)
ops=[{"op":"set","file":F,"path":["scenes","id=s3-3","events","id=e6","text"],"value":e6t},{"op":"set","file":F,"path":["scenes","id=s3-3","script"],"value":sc},
{"op":"set","file":F,"path":["scenes"],"value":None},{"op":"set","file":"journey/chapters.json","path":["chapters"],"value":ch}]
e6["text"]=e6t; ops[2]["value"]=d["scenes"]+[s34,s35]; ops=ops[2:]
json.dump({"project_id":"unpaid-loaf-2","task_id":"sa-script","role":"story_architect","artifact_type":"scene_script","schema_version":"1.0","content":{"ops":ops},"rationale":"The user found that the last picture meant nothing: the ending now shows what came of it. The coal is explained; a year later the old wrong comes round again and is put right."},open("runs/pipe-unpaid-loaf-2/mend3/proposal.json","w"),ensure_ascii=False,indent=1)
