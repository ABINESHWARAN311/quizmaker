#!/usr/bin/env python3
"""Extract AI-103 questions, answers, and answer-safe visual snapshots."""
import argparse, bisect, json, re
from pathlib import Path
from io import BytesIO
import pymupdf as fitz
from PIL import Image

Q_RE=re.compile(r"(?m)^\s*Q(?P<n>\d+)\.\s+")
def clean(s):
    s=re.sub(r"(?m)^\s*Licensed to:.*$","",s)
    s=re.sub(r"(?m)^\s*AI-103: Azure AI Apps and Agents Developer Associate - Practice Questions and Answers\s*$","",s)
    s=re.sub(r"\n{3,}","\n\n",s)
    return "\n".join(x.rstrip() for x in s.splitlines()).strip()

def classify(q,opts):
    t=q.lower()
    if re.search(r"arrange them in the correct order|perform in sequence|order the following actions|which five actions should you perform in sequence",t): return "sequence_order"
    if re.search(r"drag the appropriate|drag .* to the correct|drag and drop|what should you use for each requirement|how should you configure each pipeline",t): return "matching"
    if re.search(r"select yes if|yes if the statement is true|for each of the following statements",t): return "yes_no_matrix"
    if re.search(r"complete the (python )?code|complete the code|complete the command|complete the request",t): return "code_completion"
    if re.search(r"drop-down|dropdown|drop down|select the appropriate options|select the appropriate option|select the answer choice that completes",t): return "dropdown_or_multi_part"
    if re.search(r"which (two|three|four|five) ",t): return "multi_select"
    return "single_choice" if opts else "structured_response"

def render_visuals(doc,questions,out):
    folder=out/"question_images"; folder.mkdir(parents=True,exist_ok=True)
    for q in questions:
        if not (q["review_required"] or q["type"] in {"matching","sequence_order","dropdown_or_multi_part"}): continue
        n=q["number"]; src=q["source"]; parts=[]
        for pn in range(src["page_start"],src["page_end"]+1):
            page=doc[pn-1]; blocks=page.get_text("blocks"); y0=55
            if pn==src["page_start"]:
                starts=[b for b in blocks if re.search(rf"\bQ\s*{n}\s*\.",b[4],re.I)]
                if not starts: continue
                y0=max(0,min(b[1] for b in starts)-3)
            answers=[b for b in blocks if b[1]>=y0 and re.search(r"^\s*Answer\s*:",b[4],re.I)]
            y1=min((b[1] for b in answers),default=page.rect.height-28)-5
            if y1<=y0+20: continue
            pix=page.get_pixmap(matrix=fitz.Matrix(1.65,1.65),clip=fitz.Rect(24,y0,page.rect.width-24,y1),alpha=False)
            parts.append(Image.open(BytesIO(pix.tobytes("png"))).convert("RGB"))
            if answers:
                break  # Stop before the answer/explanation section; later pages belong to the answer.
        if parts:
            w=max(x.width for x in parts); h=sum(x.height for x in parts)+18*(len(parts)-1)
            canvas=Image.new("RGB",(w,h),"white"); y=0
            for part in parts: canvas.paste(part,(0,y)); y+=part.height+18
            canvas.save(folder/f"Q{n}.jpg",quality=88,optimize=True)
            q["image"]=f"question_images/Q{n}.jpg"

def main():
    p=argparse.ArgumentParser(); p.add_argument("pdf",type=Path); p.add_argument("--out",type=Path,default=Path("data")); a=p.parse_args()
    if not a.pdf.exists(): raise SystemExit(f"PDF not found: {a.pdf}")
    a.out.mkdir(parents=True,exist_ok=True); doc=fitz.open(a.pdf)
    pages=[x.get_text("text",sort=True) for x in doc]; starts=[]; z=0
    for t in pages: starts.append(z); z+=len(t)+3
    full="\n\f\n".join(pages); found={}
    for m in Q_RE.finditer(full):
        n=int(m.group("n"))
        if 1<=n<=226 and n not in found: found[n]=m
    missing=[n for n in range(1,227) if n not in found]
    if missing: raise SystemExit(f"Missing question headings: {missing}")
    matches=[found[n] for n in range(1,227)]; qs=[]; ans=[]
    for i,m in enumerate(matches):
        n=int(m.group("n")); end=matches[i+1].start() if i+1<len(matches) else len(full); raw=clean(full[m.start():end])
        am=re.search(r"(?m)^\s*Answer\s*:",raw); cm=re.search(r"(?m)^\s*Correct Answers?\s*:",raw)
        cut=am.start() if am else cm.start() if cm else len(raw)
        qp=raw[:cut].strip(); ap=raw[am.end():].strip() if am else raw[cm.start():].strip() if cm else ""
        qp=re.sub(rf"^Q{n}\.\s*","",qp,count=1)
        opts=[{"id":x.group(1),"text":x.group(2).strip()} for x in re.finditer(r"(?m)^\s*([A-H])\.\s+(.+?)\s*$",qp)]
        typ=classify(qp,opts); p1=max(1,bisect.bisect_right(starts,m.start())); p2=max(1,bisect.bisect_right(starts,max(m.start(),end-1)))
        visual=bool(re.search(r"\b(exhibit|following code|following request|following table|following image|following command|diagram)\b",qp,re.I)) or (not ap and not opts)
        review=visual or typ=="structured_response"
        qs.append({"id":f"Q{n}","number":n,"type":typ,"prompt":qp,"options":opts,"source":{"pdf":a.pdf.name,"page_start":p1,"page_end":p2},"review_required":review})
        ex=re.search(r"(?is)\bExplanation\s*:?(.*)$",ap)
        ans.append({"id":f"Q{n}","number":n,"answer_text":ap,"explanation":ex.group(1).strip() if ex else "","source":{"pdf":a.pdf.name,"page_start":p1,"page_end":p2},"verified":bool(ap)})
    render_visuals(doc,qs,a.out)
    (a.out/"questions.json").write_text(json.dumps({"schema_version":1,"source_pdf":a.pdf.name,"total_questions":len(qs),"questions":qs},ensure_ascii=False,indent=2),encoding="utf8")
    (a.out/"answers.json").write_text(json.dumps({"schema_version":1,"source_pdf":a.pdf.name,"total_answers":len(ans),"answers":ans},ensure_ascii=False,indent=2),encoding="utf8")
    types={k:sum(x["type"]==k for x in qs) for k in sorted({x["type"] for x in qs})}
    report={"source_pdf":a.pdf.name,"pages":len(doc),"question_count":len(qs),"types":types,"answer_text_missing":[x["id"] for x in ans if not x["answer_text"]],"review_required":[x["id"] for x in qs if x["review_required"]],"visual_images":sum(bool(x.get("image")) for x in qs)}
    (a.out/"extraction-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,indent=2))
if __name__=="__main__": main()
