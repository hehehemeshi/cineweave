"""Mend round (after readers 7 and 7): Corin's choice, the coal, offering against begging. Writes mend/proposal.json."""
import json
B={("s1-3","b10"):"Offer her every button you have. But tell her what it costs you, and you have begged; and a price that is begged is no price. Be glad that she shut her shutter on you.",
("s3-1","b1"):"It is dusk on the third Longest Night, clear and bitterly cold. Above the last field Marlhope is dark. The great frost has cracked the only oven, and the cracked oven has eaten every stack of cut wood without baking a loaf. The road is shut by snow, and there is no market.",
("s3-1","b10"):"If I say it, I have bought a loaf. I have bought everything I ever had.",
("s3-1","b11"):"'Then buy it, and go home, and come again next year,' says Maud. 'For one night,' says Corin, 'and in by dawn, every year until we are old.' He lets go of the button, and it is still on his coat. 'This one I was given,' says Corin. 'Let me have it until dawn.'",
("s3-1","b15"):"Maud kneels in the snow across from Corin and holds her two cracked hands over the red coal. For some time she looks the other way, at the hedge. 'It will be ash in an hour,' says Maud. 'Not before dawn,' says Corin. 'It is not paid for. It is like old Tibb's candle.'",
("s3-1","b16"):"'The oven is cracked, and the wood is gone,' says Maud at last. 'There is no bread in Marlhope tonight.' Corin looks at the red coal. He shuts the lid. He buttons the loaf inside his coat, and takes up the pot, and looks up the lane at one small dark window.",
("s3-2","b14"):"Corin lifts the lid and tips the red coal into the oven. There is no wood under it, and it wants none. The heat comes faster than the crack can let it go. Maud turns up her sleeves, and puts in the first of the dough.",
("s3-2","b15"):"The small window shines red over the snow. All Marlhope comes in out of the dark, with snow on its boots, and eats the bread too hot to hold. Old Tibb takes a loaf from Maud's hand, and does not bargain. A boy looks at Corin, who is eating nothing. 'Is he not hungry?' says the boy. 'He was,' says Maud, 'two years ago.'",
("s3-3","b2"):"Sunnifa has the cord in her hands. Beside the one knot for the loaf she makes a loop for the coal, and holds it open. 'I may not beg,' says Sunnifa. 'I may count. A loaf for a fire.' She says no more than that; but the loop is shaking in her fingers.",
("s3-3","b4"):"Corin looks past Sunnifa through the open gap. There are the grey field, and the thorn tree, and his own door. He looks at them for as long as it takes one star to go out. Sunnifa sees him look, and begins to smile.",
("s3-3","b5"):"Corin unbuttons his grey coat and takes out the loaf. He looks at the loaf, and at the coal. 'They were never for each other,' says Corin. He breaks the loaf in two, and gives half to Maud, and eats.",
("s3-3","b6"):"The loop slips out of the cord in Sunnifa's fingers. 'Thank you,' says Corin to Maud; and the bread grows cold in their hands. Corin puts what is left of his half inside his coat, and holds out his right hand beside the old prints. The gap is open, and his hand stops flat, as if on snow."}
E=[("s1-3","A price that is begged is no price; let him be glad of that shutter.","He may offer her every button he has, says Sunnifa; but if he tells her what it costs him he has begged, and a price that is begged is no price; let him be glad of that shutter."),
("s3-1","has eaten all the dry wood without","has eaten every stack of cut wood without"),
("s3-1","'If I say it,' says Corin, 'I have bought a loaf.' And then, 'Let me have it until dawn.'","'If I say it,' says Corin, 'I have bought a loaf. I have bought everything I ever had.' Then let him buy it, says Maud, and go home, and come again next year. 'For one night,' says Corin, 'and in by dawn, every year until we are old.' He lets the button go. 'This one I was given. Let me have it until dawn.'"),
("s3-1","She holds them over it, and has to look away.","She holds them over it, and has to look away. It will be ash in an hour, she says. 'Not before dawn,' says Corin. 'It is not paid for. It is like old Tibb's candle.'"),
("s3-1","He looks up the lane at the one small dark window.","He looks at the red coal, and up the lane at the one small dark window."),
("s3-2","Corin tips the coal into the oven, and the heat","Corin tips the coal into the oven, with no wood under it, and the heat"),
("s3-2","takes a loaf from Maud, and does not bargain.","takes a loaf from Maud, and does not bargain. 'Is he not hungry?' says a boy, looking at Corin, who eats nothing. 'He was,' says Maud, 'two years ago.'"),
("s3-3","A loaf for a fire. Say it, both of you, and come home with me.'","A loaf for a fire.' She says no more; but the loop is shaking in her fingers."),
("s3-3","He looks at the loaf, and at the coal. 'They were never for each other,' he says.","He looks past Sunnifa through the gap, at the grey field and the thorn tree and his own door, for as long as it takes one star to go out; and Sunnifa sees him look, and begins to smile. Then he takes out the loaf, and looks at it, and at the coal. 'They were never for each other,' he says.")]
ops=[]
for n in (1,3):
    f=f"journey/stage-0{n}.json"
    for sc in json.load(open("worlds/unpaid-loaf-2/"+f))["scenes"]:
        s=sc["id"]; ch={}
        for a,x,y in E:
            if a!=s: continue
            hit=[e for e in sc["events"] if x in e["text"]]; assert len(hit)==1,(s,x)
            hit[0]["text"]=hit[0]["text"].replace(x,y); ch[hit[0]["id"]]=hit[0]["text"]
        ops+=[{"op":"set","file":f,"path":["scenes","id="+s,"events","id="+i,"text"],"value":t} for i,t in ch.items()]
        k=[b for b in sc["script"] if (s,b["beat"]) in B]
        for b in k: b["text"]=B[(s,b["beat"])]
        if k: ops.append({"op":"set","file":f,"path":["scenes","id="+s,"script"],"value":sc["script"]})
json.dump({"project_id":"unpaid-loaf-2","task_id":"sa-script","role":"story_architect","artifact_type":"scene_script","schema_version":"1.0","base_version":2,"content":{"ops":ops},"rationale":"Mend round after two cold readers (7 and 7): why Corin gives up his price and what it costs him; why the coal does not burn down; an offer is not a begged price."},open("runs/pipe-unpaid-loaf-2/mend/proposal.json","w"),ensure_ascii=False,indent=1)
print(len(ops),"ops")
