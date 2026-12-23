# The Unpaid Loaf: thế giới (Story Architect)

- **Thể loại**: faery / 

## Chủ đề

- id: t_gift; question: What is a thing worth when the one who has it will not have it counted?; in_power: In the Evenland a gift shuts a door on somebody; it can be done by mistake, and it can be done on purpose; in_relations: Corin comes to pay Maud for a loaf, and finds that it is the only thing anyone has ever given him

## Luật cứng của thế giới

- id: h1; text: No one works magic. The only wonder is the law of the Evenland: what passes from hand to hand must be matched, both saying so, and nothing is spent until it is matched.; check: kind: no_skill_with; field: magic; note: Checked: no skill is magic. Not checked: that candle, loaf and coal stay unspent while unmatched.
- id: h2; text: To one of the Evenland who uses a thing unmatched the gap is snow from then on, and what is eaten cannot be matched. To one who gives and names no price it is snow at dawn, unless the gift is matched before. One who is shut out may still trade, and what he matches is matched.; note: Not checkable: no field says that the Wall is shut to one person. Told in s1-1 and s1-3; decides s3-2 and s3-3. The candle that Tibb buys (s1-1) shows that a shut-out man can match.
- id: h3; text: An unmatched thing may be carried home twice; at the third dawn the Wall is shut to its keeper whether he has used it or not.; note: Not checkable: no field counts the carryings. The dawns are s1-3, s2-3 and s3-3.
- id: h4; text: The keeper of an unmatched thing may not say what it will cost him, nor send another to say it; the keeper of the cord may count and tie and may not beg. What the giver finds out by her own asking is her own, and a price she then names counts.; note: Not checkable by code; it binds every line that Corin and Sunnifa speak to Maud before s3-1.
- id: h5; text: The loaf passes only between Maud and Corin.; check: kind: forbid_change; change: item; match: item: Maud's loaf; to: Sunnifa; kind: forbid_change; change: item; match: item: Maud's loaf; to: Tibb; note: Not checked: that no unnamed villager takes it.
- id: h6; text: There is no villain; no one is hurt or killed by another.; check: kind: forbid_change; change: status; match: to: dead; kind: forbid_change; change: injury; note: Not checked: that nobody tricks or shames Corin into staying.
- id: h7; text: Nobody lies, and the teller does not lie; a truth that is held back shows itself in things that can be read another way.; note: Not checkable. Until s2-3 no line may say that Tibb is of the Evenland; until s3-2 no line may say why the man of the cup named no price, or whose the small hand is.

## Phép / sức mạnh

- sources: craft of hands; ranking: No one on either side works magic. The one wonder is the law of the Evenland, which works of itself, like frost.; skills: id: the baking of bread; name: the baking of bread; kind: craft; owner_faction: the folk of Marlhope; acquired_by: learned at the trough from her mother; does: makes bread for a whole village at one oven; cost: cracked hands and short nights; source: flour, water, a hot oven and practice; duration: one night for one baking; limits: there is no bread without a hot oven; weakness: Marlhope has only the one oven, and clay cracks in a great frost; transmission: by: master; id: the keeping of the cord; name: the keeping of the cord; kind: craft; owner_faction: the people of the Evenland; acquired_by: handed down from one keeper of the cord to the next; does: ties a knot for each thing that passes from hand to hand, and a second beside it for what matches it; cost: the keeper may ask nothing for her own; source: a long cord and an exact mind; duration: from dusk to dawn of the Longest Night; limits: two things are counted even only when both who gave them stand there and say so; weakness: the keeper may count a thing but may not beg a price for anyone; transmission: by: master

## Xã hội

- titles: none; an old man is 'neighbour'; etiquette: In Marlhope one says thank you. The people of the Evenland say 'It is even', both of them, and a bargain is not made until both have said it.; money: cheeses, geese, wool and bread; coin is seldom seen; law: Marlhope settles its affairs in the bakehouse, while the bread is baking; belief: Yule: bread, fire and supper after the Longest Night. Of what lies behind the Wall they do not speak; they say 'the last field', and go on to speak of sheep.

## Giọng kể

- Third person, a teller of fairy tales close to one person in each scene. Grave, simple, exact sentences with a dry smile now and then; one likeness at a time, never a heap; wonders told as soberly as baking; feeling shown in hands, bread and looks, never in speeches of love; no moral drawn. The hour, the snow and the Wall are described once in a chapter.

## Nhân vật

### Corin
- **role**: a young man of the Evenland
- **age_at_start**: 24
- **gender**: male
- **want**: to be even with Maud and go safe home; and then, to keep what he was given
- **wound**: nobody has ever given him anything
- **look**: build: tall and slight; face: fair hair, grey eyes; dress: a grey coat; habit: holds whatever he is given in both hands
- **voice**: register: gentle and exact, asking small grave questions; catchphrase: What does that pay?; address: Maud: baker, later Maud; Sunnifa: sister; Tibb: sir
- **arc**: start: a thing that is not matched is a danger to be got rid of; end: the one thing he was ever given is worth more to him than the way home

### Maud
- **role**: the young baker of Marlhope
- **age_at_start**: 24
- **gender**: female
- **want**: to have her bread eaten, and then to have Corin safe
- **wound**: she has kept the oven alone since her mother died, and no one asks if she is tired
- **look**: build: small and strong; face: brown hair under a white kerchief; marks: flour to the elbows, and hands cracked with cold and work; dress: a brown gown; habit: presses her thumb into each loaf
- **voice**: register: plain, quick and warm, with a laugh in it and a temper; catchphrase: Bread is for eating; address: Corin: you there, later Corin; Sunnifa: mistress; Tibb: neighbour
- **arc**: start: a thing given is done with, and need not be thought of again; end: a gift may cost the one who takes it more than the one who gives, and is a gift still

### Sunnifa
- **role**: Corin's elder sister, keeper of the cord
- **age_at_start**: 37
- **gender**: female
- **want**: to bring all her people home by dawn, her brother first
- **wound**: she has never given anyone anything, and has never thought it strange
- **look**: build: tall and upright; face: black hair in one long plait; dress: a long grey cloak; habit: runs the cord through her fingers
- **voice**: register: stern, brief and exact; tender only in what she does; catchphrase: It is even; address: Corin: brother; Maud: baker; Tibb: sir
- **arc**: start: whoever is not even is lost; end: there is a thing that nobody can count, and for once she did it

### Tibb
- **role**: an old cheese-maker of Marlhope
- **age_at_start**: 70
- **gender**: male
- **want**: to be thought the sharpest bargainer in Marlhope
- **wound**: there is one bargain that he does not talk about
- **look**: build: round and short; face: red cheeks and white whiskers; dress: a sheepskin coat and thick mittens; habit: winks after every bargain
- **voice**: register: dry, sly and cheerful, and short when it matters; catchphrase: I had the better of them; address: Maud: my girl; Corin: young man; Sunnifa: mistress
- **arc**: start: some things are best not mentioned; end: what he did fifty years ago may be told, and he would do it again

## Địa điểm

- **Marlhope**: type: village; region: the uplands of Marlhope; terrain: a plain upland village of stone cottages about a green, with one lane going down to the last field; signature: one oven for all the village; spots: id: the market green; name: the market green; detail: a small green with stone cottages about it, lanterns on poles, and Maud's stall, a board under a wooden shutter; id: Maud's bakehouse; name: Maud's bakehouse; detail: a low stone room with one great clay oven, a kneading trough, a shelf for wood, a shelf for cups, a long table and one small window looking down the lane; id: the last field, before the Wall; name: the last field, before the Wall; detail: a long sloping field with a thorn hedge and a gate along the top, and at the bottom the Wall, a drift of snow higher than a house that lies there winter and summer, its old snow as hard as stone; at the edge of the place where the gap opens are two old hand prints
- **the Evenland**: type: far land; region: the Evenland beyond the Wall; controlled_by: the people of the Evenland; terrain: a country of still water and low hills behind the Wall, never entered in the tale; signature: two notes of a bird, and two that answer from over the water

## Vật phẩm

- **Maud's loaf**: kind: bread; holder: Maud; detail: a round brown loaf with the mark of Maud's thumb in the crust; unmatched, it stays fresh and warm
- **the white candle**: kind: candle; holder: Sunnifa; realm: the Evenland; detail: a tall white candle of the Evenland; it does not burn down until it is paid for, and then it burns out that same night
- **the cord**: kind: cord; holder: Sunnifa; realm: the Evenland; detail: a long grey cord, handed down, knotted in pairs, one knot for a thing given and one for what was given against it; far up it are one knot that stands alone and one that was only half tied
- **the silver collar**: kind: ornament; realm: the Evenland; detail: a collar of thin silver leaves, for which Corin worked a year for a smith
- **the cup with the blue ring**: kind: cup; holder: Maud; detail: a white cup with a blue ring round it and a chip in the rim; it was Maud's mother's from a child, and the blue is worn away on both sides where two small hands held it
- **the coal of Evenland fire**: kind: fire; realm: the Evenland; detail: one red coal from Corin's own hearth, in a small iron pot with a lid; it is not spent until the dawn when the Wall shuts to Corin, and from then on it needs wood like any other
- **Sunnifa's grey cloak**: kind: cloak; holder: Sunnifa; realm: the Evenland; detail: a long thick grey cloak
- **the top button of Corin's coat**: kind: button; holder: Corin; realm: the Evenland; detail: a plain horn button at the collar of Corin's grey coat

## Phe phái

- **the folk of Marlhope**: type: village; base: Marlhope; creed: There is always bread at Yule; standing: reputation: plain, hardy and slow to speak; truth: they do not ask questions, and are proud of it
- **the people of the Evenland**: type: far people; base: the Evenland; creed: It is even; standing: reputation: courteous, exact and a little sad; truth: nobody among them has ever been given anything

## Tiền sử (chuyện trước truyện)

- **pre1**: when: fifty years before the tale, on the Longest Night; text: A child of the Evenland, six years old and nobody's, came through the gap behind the packs. She was hungry, and the baker of Marlhope, meaning it kindly, put a bun in her hand; and she ate it. The keeper of the cord saw the bun and began a knot for it, and looked up to ask what had been given, and the child was gone among the stalls; so that knot was only half tied. She was on nobody's cord, so the count of the people going home was right, and no one missed her. At the gap she put out her hand and it met snow. What is eaten cannot be matched, so nobody could pay for her.; involves: Tibb; Maud; secret: s_purpose
- **pre2**: when: the same dawn; text: Tibb, a young man of the Evenland of twenty, was the last to go in but the keeper. He looked round and saw the child with her hand flat on the snow, crying. He gave her his cup, and told the keeper that he had given it and had no price. He did not tell her why, for she would have found him a price. At dawn the gap was snow to him too, and he set his hand beside the child's. Both prints are there still.; involves: Tibb; Maud; Sunnifa; secret: s_cup
- **pre3**: when: the years after; text: The baker, who had no child, brought the girl up. By the spring she had forgotten that there was a gap; she remembered only that someone gave her a cup when she was crying, and three notes of a bird's song, one of them wrong. Tibb learned to make cheese. He never told her what she had lost, nor told her daughter Maud; nobody asked him. She became the baker, and died six years before the tale.; involves: Tibb; Maud; secret: s_purpose
- **pre4**: when: every Longest Night since; text: Tibb stands at the hedge at the top of the last field, never nearer, with his mittens on, and buys one candle from the keeper for far more than it is worth, because then he may say 'It is even' with his own people. A man who is shut out may trade, and what he matches is matched. None of them knows who he is; those who knew his face are dead or come no more, and he has not told them, for they would ask him why.; involves: Tibb; secret: s_cup
- **pre5**: when: nine years before the tale; text: Sunnifa took the cord from the old keeper, her grandmother, who told her of a man who gave a cup and named no price, and could not explain the knot that is half tied. Sunnifa and Corin have no parents living, and she brought him up.; involves: Sunnifa; Corin

## Bí mật

- **s_gift**: text: one of the Evenland who gives a thing and names no price is shut out at dawn, unless it is matched before
- **s_trust**: text: an unmatched loaf may be carried home twice; if Corin eats it, or has it still unmatched at the third dawn, the Wall is shut to him for good
- **s_silence**: text: Corin may not say what the loaf will cost him, nor send anyone to say it, for a price that is begged is no price; but what Maud finds out by asking is her own
- **s_cup**: text: Tibb was once of the Evenland; it was he who gave the cup and named no price, and the gap is snow to him
- **s_purpose**: text: Tibb named no price on purpose, so that a child who had been shut out should not be alone on this side; and the child was Maud's mother
- **s_cloak**: text: Sunnifa has given her cloak and will name no price, so that her brother shall not be alone on this side; from_scene: s3-3
- **s_nothing**: text: Maud wanted nothing for the loaf; he was hungry, and that was all
