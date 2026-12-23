"""Cuts the picture-book pages out of tale.md and tale.vi.md. A line is a paragraph, some of its sentences, or pieces of it; nothing is rewritten.
Spec: "33" whole paragraph 33 | "2.1" sentence 1 of it | "2.0-2" sentences 0 to 2 | "@k" pieces from CL (en, vi), each checked against its paragraph."""
import json,re,sys
from pathlib import Path
B=Path(__file__).resolve().parent; R=B.parent
P={l:[p.strip() for p in (R/f).read_text().split("\n\n") if p.strip()] for l,f in(("en","tale.md"),("vi","tale.vi.md"))}
assert len(P["en"])==len(P["vi"])
def sents(t): return re.split(r'(?<=[.?!])(?:(?<=[.?!])|(?<=["”]))\s+(?=["“A-ZĐÁÀẢÃẠÂĂÊÔƠƯÍÌÝÚÙỦỐỒỔỞỜỚẤẦẨẮẰẲẾỀỂỆÓÒỎÉÈẸỨỪỬ])|(?<=[.?!]["”])\s+(?=\S)',t)
CL=json.loads((B/"clauses.json").read_text()) if (B/"clauses.json").exists() else {}
PAGES=[l.split("|") for l in (B/"cut.txt").read_text().splitlines() if l.strip() and l[0]!="#"]
VX=json.loads((B/"vi_sent.json").read_text()) if (B/"vi_sent.json").exists() else {}
need=set(); out=[]
for pid,shot,moment,spec in PAGES:
    pg={"id":pid.strip(),"shot":shot.strip(),"moment_vi":moment.strip(),"en":[],"vi":[],"src":[]}
    for x in spec.split():
        pg["src"].append(x)
        if x[0]=="@":
            n,e,v=CL[x[1:]]
            for l,ps in(("en",e),("vi",v)):
                at=0
                for q in ps:
                    i=P[l][n].find(q,at); assert i>=0,(x,l,q); at=i+len(q)
                pg[l].append(re.sub(r"[,;] (?=[A-ZĐCR])(?!Corin|Sunnifa|Maud|Tibb)",". "," ".join(ps)))
            continue
        n,_,s=x.partition("."); n=int(n)
        for l in("en","vi"):
            t=P[l][n]
            if s:
                a,_,b=((VX.get(x) or s) if l=="vi" else s).partition("-"); S=sents(t); z=S[int(a):int(b or a)+1]; assert z,(x,l); t=" ".join(z)
                if len(sents(P["en"][n]))!=len(sents(P["vi"][n])) and x not in VX: need.add(n)
            pg[l].append(t)
    # a line that ends or begins inside a sentence gets a full stop and a capital; no word is changed
    for l in("en","vi"): pg[l]=[(q[0].upper()+q[1:]).rstrip(",;")+("." if re.search(r"[\w,;]$",q) else "") for q in pg[l]]
    out.append(pg)
if __name__=="__main__":
    for n in sorted(need): print("LỆCH",n,"\n EN",list(enumerate(sents(P["en"][n]))),"\n VI",list(enumerate(sents(P["vi"][n]))))
    tot=0
    for ep,(a,b) in enumerate((("p01","p09"),("p10","p15"),("p16","p24"),("p25","p31"),("p32","p99")),1):
        q=[p for p in out if a<=p["id"][:3]<=b]; w=sum(len(" ".join(p["en"]).split()) for p in q); v=sum(len(" ".join(p["vi"]).split()) for p in q); tot+=w
        for p in q: p["episode"]=ep
        print("Tập",ep,len(q),"trang",w,"từ Anh",v,"tiếng Việt |"," ".join(f'{p["id"]}:{len(" ".join(p["en"]).split())}' for p in q))
    print("tổng",tot)
    (B/"pages.json").write_text(json.dumps({"note":"cut by cut_pages.py from tale.md and tale.vi.md; nothing rewritten","pages":out},ensure_ascii=False,indent=1))
