# The Thirtieth Morning: thế giới (Story Architect)

- **Thể loại**: medieval / FANTASY

## Chủ đề

- id: t_owed; question: Can a debt of blood between two houses be paid in mercy instead of blood?; in_power: the Cup heals once in thirty days, and the keeper must choose where its one healing goes: to her own beloved, or to the child of the house that killed her mother; in_relations: Ragnald demands a life from the well for his uncle's; the well's keeper gives his son's life back to him, and the true debtor is the servant who cheated both houses

## Luật cứng của thế giới

- id: h1; text: The Elder Cup heals only from a keeper's hand, and only until her fiftieth winter; in any other hand it holds common water.; check: kind: skill_users; skill: the healing of the Elder Cup; house: the keepers of the Elder Well; gender: female; max_age: 50; note: Checked: who uses the Cup (a woman of the keepers' line, under fifty). Not checked: that the Cup in another hand holds common water.
- id: h2; text: The keeper takes the hurt into her own body for three days; a death-hurt taken kills her.; check: kind: use_brings; skill: the healing of the Elder Cup; change: injury; on: user; note: Checked: every use puts a hurt on the keeper. Not checked: the three days, and that a death-hurt kills her (no field marks a hurt as deadly).
- id: h3; text: The Cup heals once in thirty days, and no more.; check: kind: skill_limit; skill: the healing of the Elder Cup; times: 1; per_days: 30; per: world; note: Counted over everyone, not per keeper.
- id: h4; text: The dead are not raised by any craft.; check: kind: no_revival

## Phép / sức mạnh

- sources: craft of arms; the well-craft; ranking: Knights are known by their deeds, not by grades. The well-craft has no grades: in each generation one woman of the keepers' line, and seldom two, has a hand the Cup will answer.; skills: id: the healing of the Elder Cup; name: the healing of the Elder Cup; kind: the well-craft; magic: standing: lawful; does: when a keeper holds the Elder Cup and speaks the name of the Elder Well, the Cup fills with the well's water wherever she is; whoever drinks it from her hand is made whole of one hurt or sickness; cost: the hurt or sickness passes into the keeper's own body and lies on her for three days; if it was a death-hurt, she dies of it within the three days; pay_each_use: True; uses: times: 1; per_days: 30; needs_items: the Elder Cup; source: the keeper's own body, and the water of the Elder Well; duration: the healing is at once; the keeper bears the hurt three days, then it leaves her; limits: the Cup heals once in thirty days, and no more; it answers only a keeper's hand, and only until her fiftieth winter; in any other hand it is a wooden cup of common water; it cannot raise the dead; if the filled Cup is spilled on the ground before anyone drinks, the healing is lost with the water, and the Cup fills not again until thirty days are out; weakness: the keeper takes the hurt as it is at the moment of drinking: a hurt left until it has become a death-hurt will kill her; a keeper can feel by laying her palm on a hurt whether it is a death-hurt, but only by touch; acquired_by: it comes in the blood of the keepers' line; the old keeper teaches the words at the well; transmission: by: family; family: the keepers of the Elder Well; restricted: only to a daughter of the keepers' line; id: a knight's sword-play; name: a knight's sword-play; kind: craft of arms; weapon: sword; does: fights on foot or horseback with a long sword; cost: a long fight leaves a man spent; source: a strong arm and long training; duration: one fight; limits: one man against many can only hold a narrow place, a door or a stair; weakness: he fights without a shield when he travels light; acquired_by: years as a squire at Greyhallow, beside the young Ragnald; transmission: by: squire

## Xã hội

- titles: Lord for the master of a hall, Sir before a knight's name, Dame for an older woman of standing, Mother for an old countrywoman; etiquette: A man who swears to serve a woman kneels and lays his sword across her hands; a knight swears fealty to his lord with his hands between the lord's; money: silver pennies; the keepers take no pay for the Cup, only bread and wool; law: the lord judges in his hall and may hang a man taken in his house by night; the keepers of the Elder Well are under no lord, by old custom, and a lord who slays a keeper of the holy well is put out by the Church and his neighbours; belief: the Church blesses the Elder Well as a holy spring; folk say the Cup must never be bought

## Giọng kể

- Third person, close to one person in each scene. Plain, unhurried sentences joined by 'and'; some archaic words (yea, nay, thou to one person, ye to many); outward detail of water, wood, cloth and weather; feelings shown in deeds and speech.

## Nhân vật

### Ermyn
- **role**: the young keeper of the Elder Well, the only hand the Cup now answers
- **age_at_start**: 20
- **gender**: female
- **want**: to come home to the well alive with Gerwin, and to owe Greyhallow nothing
- **wound**: her mother Wynna was cheated to her death at Greyhallow, and Greyhallow now calls her a murderess
- **look**: build: tall and long-limbed; face: black hair in one long plait, grey-green eyes; marks: a small white scar on the palm of her right hand; dress: a green kirtle kilted up for work, a grey hood, bare feet at home and brogues on the road; habit: rubs her thumb across the scar on her palm when she is thinking
- **voice**: register: quick and plain, asks straight questions; thou to Gerwin, ye to the lord until she has cause to soften; catchphrase: Say it plainly; address: Gerwin: Gerwin; Ragnald of Greyhallow: lord; Odric: steward; Wulfric: little one
- **arc**: start: Greyhallow took my mother's life; it shall never have a gift of mine; end: the price of the Cup is mine to give, and I give it where it is most needed, even to a child of Greyhallow

### Fell
- **role**: Gerwin's great grey wolfhound
- **age_at_start**: 6
- **gender**: male
- **want**: to stay by his master and guard whom his master guards
- **look**: build: a great rough-coated wolfhound, as tall as a yearling calf; face: a long grey muzzle and amber eyes; marks: a torn left ear; dress: a collar of red leather with a brass ring; habit: lies down across the feet of whoever he guards
- **voice**: register: no speech; a low growl, a deep bark

### Gerwin
- **role**: a knight without a lord, warden of the Elder Well and Ermyn's plighted man; once a foundling squire of Greyhallow
- **age_at_start**: 25
- **gender**: male
- **want**: to keep Ermyn and the well safe, and never to bend his knee to Greyhallow again
- **wound**: a foundling raised at Greyhallow to be used, who broke with the house that made him
- **look**: build: broad-shouldered, of middling height; face: yellow hair cut short, a white scar through his left eyebrow; dress: an old shirt of mail under a grey surcoat with the black tower cut from the breast, a short blue cloak, a sword in a red-leather scabbard; habit: rests his hand on the hound's neck when he is unsure
- **voice**: register: courteous and earnest, slow to speak ill of anyone; thou to Ermyn, plain and cold to Ragnald; catchphrase: On my faith; address: Ermyn: Ermyn; Ragnald of Greyhallow: Ragnald, without a title; Odric: Master Odric; Fell: Fell; Wulfric: lad
- **arc**: start: Greyhallow is my enemy now, every stone and soul of it; end: the child of Greyhallow is no enemy of mine

### Odric
- **role**: the old steward of Greyhallow, keeper of its keys and nurse of the sick child
- **age_at_start**: 64
- **gender**: male
- **want**: to rule Greyhallow himself after forty years of serving it
- **wound**: forty years a servant; Hulmar promised him a manor and never gave it
- **look**: build: small and stooping, soft-handed; face: a soft white beard, mild pale-blue eyes; dress: a long grey gown, a bunch of keys and a little black horn box hung at his girdle; habit: rubs the little horn box at his girdle with his thumb when he is uneasy
- **voice**: register: soft, slow and fatherly, full of 'little lord' and 'by your leave'; never raises his voice until he is cornered; catchphrase: By your leave, my lord; address: Ragnald of Greyhallow: my lord; Ermyn: mistress keeper; Wulfric: little lord; Gerwin: Gerwin, lad
- **arc**: start: Greyhallow will be mine when the boy is dead and the lord is undone; end: a servant who grasps at his lord's house hangs from its gate

### Ragnald of Greyhallow
- **role**: lord of Greyhallow, Hulmar's nephew and heir, father of the wasting child
- **age_at_start**: 32
- **gender**: male
- **want**: that his son Wulfric live, at any cost to the keeper
- **wound**: his wife died bearing Wulfric, and the boy is all he has
- **look**: build: tall and lean, long in the arm; face: a black beard cut close, deep-set dark eyes; marks: a seal-ring of his uncle's on his thumb; dress: a black surcoat with a grey tower on the breast over mail, a black cloak, a sword at his side; habit: grips his sword-belt with both hands when he is crossed
- **voice**: register: short, hard and proud; never begs, gives orders; softens only to his son; catchphrase: What is owed shall be paid; address: Ermyn: keeper; Gerwin: foundling; Odric: old friend; Wulfric: my son
- **arc**: start: the keeper owes Greyhallow a life for my uncle's, and a lord takes what his house needs; end: Greyhallow owes the keepers of the Elder Well a life, and pays it in peace

### Wulfric
- **role**: Ragnald's only son and heir, wasting in the tower bower
- **age_at_start**: 7
- **gender**: male
- **want**: to get up and run in the yard again, and to have a hound of his own
- **look**: build: small and thin, wasted to the bone; face: fair hair like flax, great dark eyes in a white face; dress: a white linen shirt and a little gown of blue wool, a fur coverlet; habit: plucks at the fur of his coverlet
- **voice**: register: a small child's plain speech, grave and curious; catchphrase: Will it be bitter?; address: Ragnald of Greyhallow: father; Odric: Odric; Ermyn: keeper; Gerwin: the knight; Fell: the great dog

## Địa điểm

- **Elderwell**: type: keeper's stead; region: the Holmdale; terrain: a small clearing at the west edge of Ashenleigh wood, with a spring under an old elder tree and one low house; the wood lies to the east, and the high road to Greyhallow runs along the foot of the clearing on its west side, then bends round the north of the wood; signature: the spring talks to itself all night, and the elder flowers smell sweet and sour; spots: id: the keepers' house; name: the keepers' house; detail: a low house of grey field-stone roofed with turf; one room with a hearth in the middle, a box-bed, a spinning stool, and a niche in the wall above the hearth where the Elder Cup stands; a byre at the back; id: the Elder Well; name: the Elder Well; detail: a spring rising into a round basin of mossy stone under an old elder tree, a flat stone seat beside the basin, the house door twenty paces off, the wood behind it to the east (the sun rises over the wood) and the high road below it to the west (the sun sets above the road)
- **Ashenleigh**: type: forest; region: the Holmdale; terrain: a wide wood of beech and holly between Elderwell on its west edge and Greyhallow beyond its east edge, with no road, only the keepers' path that a stranger would lose; a day and a half's walk through; signature: grey beech trunks like pillars, and no sound of birds after noon; spots: id: the charcoal-burners' hearth; name: the charcoal-burners' hearth; detail: a round black floor of old charcoal in a beech glade, about half-way through the wood by the keepers' path: a long day's walk from Elderwell, half a day on to Greyhallow; a fallen trunk for a seat, a brook ten paces off
- **Greyhallow**: type: lord's hall; region: the Holmdale; terrain: a grey stone hall and tower on a bare hill east of Ashenleigh, with a walled yard and a gate facing the wood; controlled_by: the House of Greyhallow; signature: wind always on the hill, and a black tower on a grey banner over the gate; spots: id: the lord's bower; name: the lord's bower; detail: a high chamber in the tower above the hall, reached by the turning stair; once Lord Hulmar's, now the sick child's: a great bed hung with green, the hangings drawn back, a deep corner by the door where the hangings fall to the floor, two narrow windows, a brazier of coals, a stool by the bed, one door to the stair; id: the turning stair; name: the turning stair; detail: a narrow stone stair turning down from the bower to the hall, wide enough for one man, a torch in an iron ring halfway down; id: the yard and gate; name: the yard and gate; detail: a walled yard of beaten earth below the hall door, stables along one wall, and a gate of oak facing the wood, kept by an old gate-ward; a postern beside the gate; the door to the undercroft, a vaulted cellar under the hall where prisoners are kept in irons, opens off the yard; id: the hall; name: the hall; detail: a long hall of grey stone below the tower: a hearth down the middle, benches along the walls, the lord's high board on a dais at the upper end, the foot of the turning stair in one corner, and at the lower end one narrow door out to the yard, wide enough for one man

## Vật phẩm

- **the Elder Cup**: kind: cup; holder: Ermyn; detail: a small cup of dark elder-wood, no bigger than two hands, bound at the rim with a band of silver graven with elder leaves
- **Gerwin's sword**: kind: weapon; weapon_type: sword; holder: Gerwin; detail: a plain long sword in a scabbard of worn red leather
- **Odric's horn box**: kind: box; holder: Odric; detail: a little round box of black horn with a lid, no bigger than a walnut, hung on a thong at Odric's girdle beside his keys; inside, a grey powder
- **the boy's posset-cup**: kind: cup; detail: a little cup of yellow horn with a silver lip, in which Odric brings the boy a posset of warm milk and honey every night

## Phe phái

- **the House of Greyhallow**: type: lord's house; base: Greyhallow; leader_name: Ragnald of Greyhallow; creed: What the lord needs, the land gives; standing: reputation: a hard house, newly in the hands of Hulmar's nephew Ragnald, who blames the keeper of the Elder Well for his uncle's death; truth: its old steward Odric is poisoning the heir and means to rule the house himself; goals: id: g_heal; text: Make the keeper of the Elder Well heal the lord's son Wulfric, willing or no; steps: 3; start: 0
- **the keepers of the Elder Well**: type: keepers of a holy spring; base: Elderwell; leader_name: Ermyn; creed: The Cup is never bought; standing: reputation: the keeper's line of Elderwell, under no lord by old custom; truth: one young keeper, her plighted warden and his hound

## Tiền sử (chuyện trước truyện)

- **pre1**: when: nineteen years before the tale, when Ermyn was a babe; text: Lord Hulmar of Greyhallow was gored in the breast by a boar. He sent for the keeper Wynna, Ermyn's mother. His people kept the wound bound in linen and told her it was a lesser hurt, so she did not lay her palm on it; she healed him with the Elder Cup, took the death-wound into herself and died at Greyhallow. Hulmar buried her quietly and sent the Cup back to Elderwell by a pedlar, who gave out that Wynna had run off with him.; involves: Ermyn; secret: s_wynna
- **pre2**: when: eight years before the tale, in Ermyn's twelfth summer; involves: Ermyn; text: Ashild, Ermyn's aunt, elder sister of her mother Wynna, who raised her at the well and was keeper of the Elder Well until the Cup left her hand in her fiftieth winter, taught Ermyn at the well the name of the Elder Well and the laying-on of the palm that tells a death-hurt by touch, because the words of the well must not die with her and the healing of the Elder Cup is Ermyn's by blood. She taught her too the simples of Ashenleigh, and which roots never to dig.
- **pre3**: when: last late summer, seven months before the tale (the tale of The Elder Cup); involves: Ermyn; Gerwin; Fell; text: Gerwin, then Lord Hulmar's sworn knight, came with his hound Fell to fetch the keeper to heal his wasting lord. At Greyhallow Ermyn learned how her mother died, and Ashild owned she had known it all along and was forgiven. Hulmar, dying, followed them to the Elder Well in a litter; there Ermyn gave the Cup's one healing to Gerwin, who had taken a spear-thrust for her, before Hulmar's eyes, and bore the wound three days. Hulmar snatched the Cup, drank common water from it, and died at the basin, denied; his men carried him home. Gerwin cut the black tower of Greyhallow from his surcoat and plighted himself to Ermyn as warden of the Elder Well.
- **pre4**: when: last autumn and winter; involves: Ragnald of Greyhallow; Wulfric; Gerwin; text: Ragnald, Hulmar's nephew and heir, who had been a squire at Greyhallow beside the foundling Gerwin, became lord of Greyhallow. The men who carried Hulmar home told him the keeper healed a runaway knight before his uncle's eyes and let his uncle die at her feet. At midwinter Ragnald's only son Wulfric, whose mother died at his birth, began to waste; no leech could name the sickness.
- **pre5**: when: forty years before the tale and since; involves: Odric; text: Odric came to Greyhallow as Hulmar's body-servant and rose to be steward; he holds the keys of the house, keeps its accounts and has the care of the sick child. Hulmar promised him a manor of his own and never gave it.

## Bí mật

- **s_wynna**: text: Ermyn's mother Wynna did not run off with a pedlar: nineteen years ago, at Greyhallow, she took Lord Hulmar's death-wound from a boar's tusk with the Elder Cup, on his word that it was a lesser hurt, and died of it there; the pedlar was a tale Hulmar gave out. So Ermyn did not let Hulmar die for spite: he had cheated her mother to her death and came meaning her to die the same way.
- **s_poison**: text: Wulfric's wasting is no sickness: someone in Greyhallow is poisoning him, a little at a time, every day, so that he seems to waste of a sickness
- **s_poisoner**: text: The poisoner is Odric the steward: since midwinter he has put a pinch of grey powder from the little black horn box at his girdle into the boy's night posset every evening
- **s_design**: text: Odric means the boy to die before the Cup can heal him, Ragnald to hang the keeper for it, and the Church and the dale-folk to put out a lord who hanged a keeper of the holy well, so that Odric, who holds the keys, rules Greyhallow; Ragnald rode from Greyhallow for the keeper of his own will, but it was Odric who, when the dale-folk at the ford of Holmford said the Cup was spent that very day, counselled him to go on up to the well that night and take her anyway
- **s_linen**: text: It was Odric, then Hulmar's body-servant, who bound Hulmar's boar-wound in linen nineteen years ago at his lord's bidding and swore to Wynna it was a lesser hurt, so that she would not lay her palm on it and know it for a death-hurt
