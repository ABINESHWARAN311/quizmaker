#!/usr/bin/env python3
"""Extract the 226 AI-103 questions and answers into separate JSON files."""
import argparse,json,re
from pathlib import Path
import fitz
Q_RE=re.compile(r"(?m)^\s*Q(?P<n>\d+)\.\s+")
def clean(s):
 s=re.sub(r"(?m)^\s*Licensed to:.*$","",s)
 s=re.sub(r"(?m)^\s*AI-103: Azure AI Apps and Agents Developer Associate - Practice Questions and Answers\s*$","",s)
 s=re.sub(r"\n{3,}","\n\n",s)
 return "\n".join(x.rstrip() for x in s.splitlines()).strip()
def classify(q,opts):
 t=q.lower()
 if re.search(r"arrange them in the correct order|perform in sequence|order the following actions",t):return "sequence_order"
 if re.search(r"drag the appropriate|drag .* to the correct|drag and drop|configure each pipeline",t):return "matching"
 if re.search(r"select yes if|yes if the statement is true|for each of the following statements",t):return "yes_no_matrix"
 if re.search(r"complete the (python )?code|complete the code|complete the command|complete the request",t):return "code_completion"
 if re.search(r"drop-down|dropdown|drop down|select the appropriate options|select the appropriate option",t):return "dropdown_or_multi_part"
 if re.search(r"which (two|three|four|five) ",t):return "multi_select"
 return "single_choice" if opts else "structured_response"
def main():
 p=argparse.ArgumentParser();p.add_argument("pdf",type=Path);p.add_argument("--out",type=Path,default=Path("data"));a=p.parse_args()
 if not a.pdf.exists():raise SystemExit(f"PDF not found: {a.pdf}")
 a.out.mkdir(parents=True,exist_ok=True);doc=fitz.open(a.pdf);pages=[x.get_text("text",sort=True) for x in doc];full="\n\f\n".join(pages)
 found={}
 for m in Q_RE.finditer(full):
  n=int(m.group("n"))
  if 1<=n<=226 and n not in found:found[n]=m
 missing=[n for n in range(1,227) if n not in found]
 if missing:raise SystemExit(f"Missing question headings: {missing}")
 ms=[found[n] for n in range(1,227)];starts=[];z=0
 for t in pages:starts.append(z);z+=len(t)+3
 import bisect
 qs=[];ans=[]
 for i,m in enumerate(ms):
  n=int(m.group("n"));end=ms[i+1].start() if i+1<len(ms) else len(full);raw=clean(full[m.start():end])
  am=re.search(r"(?m)^\s*Answer\s*:",raw)
  cm=re.search(r"(?m)^\s*Correct Answers?\s*:",raw)
  cut=am.start() if am else cm.start() if cm else len(raw)
  qp=raw[:cut].strip();ap=raw[am.end():].strip() if am else raw[cm.start():].strip() if cm else ""
  qp=re.sub(rf"^Q{n}\.\s*","",qp,count=1)
  matches=list(re.finditer(r"(?m)^\s*([A-H])\.\s+(.+?)\s*$",qp));opts=[{"id":x.group(1),"text":x.group(2).strip()} for x in matches]
  typ=classify(qp,opts);p1=max(1,bisect.bisect_right(starts,m.start()));p2=max(1,bisect.bisect_right(starts,max(m.start(),end-1)))
  visual=bool(re.search(r"\b(exhibit|following code|following request|following table|following image|following command|diagram)\b",qp,re.I)) or (not ap and not opts)
  qs.append({"id":f"Q{n}","number":n,"type":typ,"prompt":qp,"options":opts,"source":{"pdf":a.pdf.name,"page_start":p1,"page_end":p2},"review_required":visual or typ=="structured_response"})
  ex=re.search(r"(?is)\bExplanation\s*:?(.*)$",ap)
  ans.append({"id":f"Q{n}","number":n,"answer_text":ap,"explanation":ex.group(1).strip() if ex else "","source":{"pdf":a.pdf.name,"page_start":p1,"page_end":p2},"verified":bool(ap)})
 (a.out/"questions.json").write_text(json.dumps({"schema_version":1,"source_pdf":a.pdf.name,"total_questions":len(qs),"questions":qs},ensure_ascii=False,indent=2),encoding="utf8")
 (a.out/"answers.json").write_text(json.dumps({"schema_version":1,"source_pdf":a.pdf.name,"total_answers":len(ans),"answers":ans},ensure_ascii=False,indent=2),encoding="utf8")
 types={k:sum(q["type"]==k for q in qs) for k in sorted({q["type"] for q in qs})}
 report={"source_pdf":a.pdf.name,"pages":len(doc),"question_count":len(qs),"types":types,"answer_text_missing":[x["id"] for x in ans if not x["answer_text"]],"review_required":[x["id"] for x in qs if x["review_required"]]}
 (a.out/"extraction-report.json").write_text(json.dumps(report,indent=2),encoding="utf8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
