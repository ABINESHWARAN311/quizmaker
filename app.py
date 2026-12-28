import json, random, re
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"
matcher=components.declare_component("quiz_drag_matcher",path=str(ROOT/"components"/"matcher"))
st.set_page_config(page_title="AI-103 | Practice Lab",page_icon="🧠",layout="wide")

@st.cache_data
def load_bank():
    q=json.loads((DATA/"questions.json").read_text(encoding="utf-8"))
    a=json.loads((DATA/"answers.json").read_text(encoding="utf-8"))
    return q.get("questions",[]),{x["id"]:x for x in a.get("answers",[])}

questions,answer_map=load_bank()
if not questions:
    st.error("Question bank is empty. Extract the PDF or install the question-data ZIP.")
    st.stop()

TYPE_NAMES={"single_choice":"Single choice","multi_select":"Multiple select","matching":"Drag & drop matching","yes_no_matrix":"Yes / No matrix","code_completion":"Code completion","dropdown_or_multi_part":"Dropdown / multi-part","sequence_order":"Sequence / ordering","structured_response":"Exhibit / structured"}
Q6_TOOLS=["Code interpreter","Computer use","File search","Grounding with Bing Search","Microsoft Fabric"]
Q6_TARGETS=["Access up-to-date information from public websites","Perform calculations during conversations","Retrieve information from documents uploaded directly to the agent"]
Q6_KEY=["Grounding with Bing Search","Code interpreter","File search"]

def answer_key(qid):
    if qid=="Q6": return Q6_KEY
    raw=answer_map.get(qid,{}).get("answer_text","")
    m=re.search(r"(?:Correct Answers?|Answer)\\s*:\\s*([A-H](?:\\s*(?:,|and)\\s*[A-H])*)",raw,re.I)
    if not m: m=re.search(r"^\\s*([A-H](?:\\s*(?:,|and)\\s*[A-H])*)\\.",raw,re.M)
    return re.sub(r"[^A-H]","",m.group(1).upper()) if m else None

def start_test(start,end,count,shuffle):
    pool=[q for q in questions if start<=q["number"]<=end]
    if shuffle: random.shuffle(pool)
    st.session_state.test=pool[:count]
    st.session_state.responses={}; st.session_state.confirmed={}; st.session_state.index=0; st.session_state.finished=False
    st.rerun()

if "test" not in st.session_state: st.session_state.test=None
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.block-container{max-width:1240px;padding-top:1.35rem;padding-bottom:3rem}
.hero{background:linear-gradient(120deg,#101d35,#173d5e 60%,#176b73);padding:28px 32px;border-radius:20px;color:white;margin-bottom:22px}
.hero h1{font-family:Manrope,sans-serif;font-size:32px;margin:0}.hero p{color:#d5e5f2;margin:7px 0 0}
.eyebrow{font-size:11px;font-weight:700;letter-spacing:1.3px;text-transform:uppercase;color:#63819c}
.qhead{background:var(--secondary-background-color);border:1px solid var(--border-color);border-radius:16px;padding:20px 22px;margin:12px 0 18px}
.qhead h2{font-family:Manrope,sans-serif;font-size:21px;line-height:1.48;margin:8px 0 0}
.stButton>button{border-radius:10px;font-weight:600;min-height:42px}
[data-testid="stMetric"]{border:1px solid var(--border-color);border-radius:13px;padding:14px;background:var(--secondary-background-color)}
</style>
""",unsafe_allow_html=True)

if st.session_state.test is None:
    st.markdown('<div class="hero"><div class="eyebrow" style="color:#a8d6e8">Certification practice workspace</div><h1>🧠 AI-103 Quizmaker</h1><p>Build a focused practice exam from your question bank.</p></div>',unsafe_allow_html=True)
    maximum=max(q["number"] for q in questions)
    st.subheader("Configure your practice test")
    c1,c2,c3=st.columns(3)
    with c1: start=st.number_input("Starting question",1,maximum,1,1)
    with c2: end=st.number_input("Ending question",1,maximum,min(50,maximum),1)
    available=sum(start<=q["number"]<=end for q in questions) if end>=start else 0
    with c3: count=st.number_input("Number of questions",1,max(1,available),min(30,max(1,available)),1,disabled=available==0)
    shuffle=st.toggle("Shuffle questions",True)
    st.caption(f"Question pool: Q{start}–Q{end} · {available} available · {len(questions)} total")
    if end<start: st.error("Ending question must be greater than or equal to starting question.")
    if st.button("Start practice exam",type="primary",use_container_width=True,disabled=end<start or available==0):
        start_test(int(start),int(end),int(count),shuffle)
    with st.expander("Question bank breakdown"):
        counts={}
        for q in questions: counts[q.get("type","unknown")]=counts.get(q.get("type","unknown"),0)+1
        st.dataframe([{"Question type":TYPE_NAMES.get(k,k),"Count":v} for k,v in sorted(counts.items())],hide_index=True,use_container_width=True)
    st.stop()

test=st.session_state.test
if st.session_state.finished:
    st.markdown('<div class="hero"><div class="eyebrow" style="color:#a8d6e8">Exam completed</div><h1>Your practice results</h1><p>Review your responses and revisit questions that need attention.</p></div>',unsafe_allow_html=True)
    correct=graded=0
    for q in test:
        k=answer_key(q["id"]); r=st.session_state.responses.get(q["id"])
        if k:
            graded+=1
            if q["id"]=="Q6": correct+=int(r==Q6_KEY)
            elif isinstance(k,str): correct+=int(r==k or (isinstance(r,list) and "".join(sorted(r))=="".join(sorted(k))))
    a,b,c=st.columns(3); a.metric("Questions attempted",len(test)); b.metric("Auto-graded correct",f"{correct}/{graded}"); c.metric("Accuracy",f'{round(correct/graded*100) if graded else 0}%')
    st.info(f"{len(test)-graded} questions need manual review or have answer formats that cannot yet be reliably auto-graded.")
    for i,q in enumerate(test,1):
        ans=answer_map.get(q["id"],{}); img=q.get("image"); response=st.session_state.responses.get(q["id"],"Not answered")
        with st.expander(f'{i}. {q["id"]} · {TYPE_NAMES.get(q.get("type"),"Question")}'):
            st.write(q["prompt"])
            if img and (DATA/img).exists(): st.image(str(DATA/img),use_container_width=True)
            st.write("**Your answer:**",response)
            if ans.get("answer_text"): st.write("**Answer from PDF:**",ans["answer_text"])
            if ans.get("explanation"): st.write("**Explanation:**",ans["explanation"])
    if st.button("Create another exam",type="primary"): st.session_state.test=None; st.rerun()
    st.stop()

idx=st.session_state.index; q=test[idx]; ans=answer_map.get(q["id"],{}); key=answer_key(q["id"])
confirmed=st.session_state.confirmed.get(q["id"],False); response=st.session_state.responses.get(q["id"])
with st.sidebar:
    st.markdown("### Exam navigator")
    st.progress((idx+1)/len(test)); st.caption(f"Question {idx+1} of {len(test)}")
    for j,item in enumerate(test):
        label=("✓ " if st.session_state.confirmed.get(item["id"]) else "")+f'{j+1:02d} · {item["id"]}'
        if st.button(label,key=f"nav{j}",use_container_width=True): st.session_state.index=j; st.rerun()
    st.divider(); st.caption(f'Selected range: Q{min(x["number"] for x in test)}–Q{max(x["number"] for x in test)}')

h1,h2=st.columns([4,1])
h1.markdown('<div class="eyebrow">AI-103 · Azure AI Apps and Agents Developer Associate</div>',unsafe_allow_html=True)
h2.metric("Progress",f"{idx+1}/{len(test)}")
st.progress((idx+1)/len(test))
safe_prompt=q["prompt"].replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\n","<br>")
st.markdown(f'<div class="qhead"><div class="eyebrow">{q["id"]} · {TYPE_NAMES.get(q.get("type"),"Question")}</div><h2>{safe_prompt}</h2></div>',unsafe_allow_html=True)
img=q.get("image")
if img and (DATA/img).exists():
    with st.container(border=True):
        st.caption("Original question exhibit — answer section excluded")
        st.image(str(DATA/img),use_container_width=True)

if not confirmed:
    st.markdown("#### Your response")
    if q["id"]=="Q6":
        response=matcher(tools=Q6_TOOLS,targets=Q6_TARGETS,default=response if isinstance(response,list) else [""]*3,key="q6_matcher")
        if response and all(response): st.caption("All three requirements have an assigned tool.")
    elif q.get("type")=="single_choice" and q.get("options"):
        opts={f'{o["id"]}. {o["text"]}':o["id"] for o in q["options"]}; labels=list(opts)
        chosen=st.radio("Choose one answer",labels,index=labels.index(next((x for x in labels if opts[x]==response),"")) if response in opts.values() else None,key=f"choice_{q['id']}")
        response=opts[chosen] if chosen else None
    elif q.get("type")=="multi_select" and q.get("options"):
        opts={f'{o["id"]}. {o["text"]}':o["id"] for o in q["options"]}
        selected=st.multiselect("Select all that apply",list(opts),default=[x for x in opts if response and opts[x] in response],key=f"multi_{q['id']}")
        response=[opts[x] for x in selected]
    elif q.get("type")=="yes_no_matrix":
        response=st.text_input("Enter Yes/No responses in order, separated by commas",value=response if isinstance(response,str) else "",key=f"matrix_{q['id']}")
    else:
        response=st.text_area("Enter your response",value=response if isinstance(response,str) else "",height=130,key=f"text_{q['id']}",placeholder="Enter your answer…")
    valid=bool(response) and (not isinstance(response,list) or all(response))
    if st.button("Confirm answer",type="primary",disabled=not valid,use_container_width=True):
        st.session_state.responses[q["id"]]=response; st.session_state.confirmed[q["id"]]=True; st.rerun()
else:
    st.success("Response confirmed")
    if q["id"]=="Q6":
        if response==Q6_KEY: st.success("Correct — all three tools are matched correctly.")
        else: st.error("Not quite. Review the correct mapping below.")
        with st.expander("Show correct mapping"): st.write(dict(zip(Q6_TARGETS,Q6_KEY)))
    elif key:
        ok=response==key or (isinstance(response,list) and "".join(sorted(response))=="".join(sorted(key)))
        (st.success if ok else st.error)("Correct!" if ok else f"Incorrect. Correct answer: {key}")
    else: st.info("Response recorded. This question requires manual review.")
    if ans.get("answer_text"):
        with st.expander("Answer and explanation"): st.write(ans["answer_text"]); st.write(ans.get("explanation",""))

prev,nxt=st.columns(2)
with prev:
    if st.button("← Previous",disabled=idx==0,use_container_width=True): st.session_state.index-=1; st.rerun()
with nxt:
    label="Finish exam" if idx==len(test)-1 else "Next question →"
    if st.button(label,disabled=not confirmed,type="primary",use_container_width=True):
        if idx==len(test)-1: st.session_state.finished=True
        else: st.session_state.index+=1
        st.rerun()
