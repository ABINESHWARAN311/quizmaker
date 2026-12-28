import json, random, re
from pathlib import Path
import streamlit as st

ROOT=Path(__file__).parent
@st.cache_data
def load():
    q=json.loads((ROOT/'data/questions.json').read_text(encoding='utf-8')).get('questions',[])
    a=json.loads((ROOT/'data/answers.json').read_text(encoding='utf-8')).get('answers',[])
    return q,{x['id']:x for x in a}
qs,answers=load()
st.set_page_config(page_title='AI-103 Quizmaker',page_icon='🧠',layout='wide')
TYPES={'single_choice':'Single choice','multi_select':'Multiple select','matching':'Matching','yes_no_matrix':'Yes / No matrix','code_completion':'Code completion','dropdown_or_multi_part':'Dropdown / multi-part','sequence_order':'Sequence / ordering','structured_response':'Structured response / exhibit'}
def key_for(s):
    m=re.search(r'(?:Correct Answers?|Answer)\\s*:\\s*([A-H](?:\\s*(?:,|and)\\s*[A-H])*)',s or '',re.I)
    if not m: m=re.search(r'^\\s*([A-H](?:\\s*(?:,|and)\\s*[A-H])*)\\.',s or '',re.M)
    return re.sub('[^A-H]','',m.group(1).upper()) if m else None
def begin(start,end,count,shuffle):
    pool=[q for q in qs if start<=q['number']<=end]
    if shuffle: random.shuffle(pool)
    st.session_state.test=pool[:count]; st.session_state.i=0
    st.session_state.responses={}; st.session_state.confirmed={}; st.session_state.done=False
    st.rerun()
if not qs:
    st.error('Question bank is empty. Put AI-103.pdf in this folder and run the extraction command in the README.')
    st.stop()
st.title('🧠 AI-103 Quizmaker')
if 'test' not in st.session_state: st.session_state.test=None
if st.session_state.test is None:
    st.markdown('### Configure your practice test')
    maximum=max(q['number'] for q in qs)
    c1,c2,c3=st.columns(3)
    with c1: start=st.number_input('Start question',1,maximum,1)
    with c2: end=st.number_input('End question',1,maximum,min(50,maximum))
    available=sum(start<=q['number']<=end for q in qs) if end>=start else 0
    with c3: count=st.number_input('Questions in this test',1,max(1,available),min(30,max(1,available)),disabled=available==0)
    shuffle=st.toggle('Shuffle question order',True)
    st.caption(f'Inclusive range Q{start}–Q{end}: {available} questions available.')
    if end<start: st.error('End question must be greater than or equal to start question.')
    if st.button('Start practice test',type='primary',disabled=end<start or available==0):
        begin(int(start),int(end),int(count),shuffle)
    st.stop()
test=st.session_state.test
if st.session_state.done:
    graded=correct=0
    for q in test:
        k=key_for(answers.get(q['id'],{}).get('answer_text','')); r=st.session_state.responses.get(q['id'])
        if k:
            graded+=1
            if (''.join(sorted(r))==''.join(sorted(k))) if isinstance(r,list) else r==k: correct+=1
    st.header('Practice test results')
    a,b,c=st.columns(3); a.metric('Questions',len(test)); b.metric('Correct',f'{correct}/{graded}'); c.metric('Accuracy',f'{round(correct/graded*100) if graded else 0}%')
    st.info(f'{len(test)-graded} responses need manual review; the PDF answer key could not be reliably auto-graded for those formats.')
    for n,q in enumerate(test,1):
        ans=answers.get(q['id'],{})
        with st.expander(f"{n}. {q['id']} — {TYPES.get(q.get('type'),'Question')}"):
            st.write(q['prompt']); st.write('Your answer:',st.session_state.responses.get(q['id'],'Not answered'))
            if ans.get('answer_text'): st.write('Answer from PDF:',ans['answer_text'])
            if ans.get('explanation'): st.write('Explanation:',ans['explanation'])
    if st.button('Create another test',type='primary'): st.session_state.test=None; st.rerun()
    st.stop()
i=st.session_state.i; q=test[i]; ans=answers.get(q['id'],{}); confirmed=st.session_state.confirmed.get(q['id'],False)
st.progress((i+1)/len(test)); st.caption(f"Question {i+1} of {len(test)} · {q['id']} · {TYPES.get(q.get('type'),'Question')}")
st.markdown('## '+q['prompt'].replace('\n','  \n'))
if q.get('review_required'):
    st.warning(f"Visual/exhibit content may be missing. Check PDF page(s) {q.get('source',{}).get('page_start','?')}–{q.get('source',{}).get('page_end','?')}.")
value=st.session_state.responses.get(q['id'])
if not confirmed:
    opts=q.get('options',[])
    if q.get('type')=='single_choice' and opts:
        labels={f"{o['id']}. {o['text']}":o['id'] for o in opts}
        chosen=st.radio('Select one',list(labels),index=next((j for j,v in enumerate(labels.values()) if v==value),None),key=q['id']+'_one')
        value=labels[chosen]
    elif q.get('type')=='multi_select' and opts:
        labels={f"{o['id']}. {o['text']}":o['id'] for o in opts}
        chosen=st.multiselect('Select all that apply',list(labels),default=[k for k,v in labels.items() if value and v in value],key=q['id']+'_many')
        value=[labels[x] for x in chosen]
    else:
        value=st.text_area('Your answer',value=value if isinstance(value,str) else '',height=150,key=q['id']+'_text')
    if st.button('Confirm answer',type='primary',disabled=value is None or value=='' or value==[]):
        st.session_state.responses[q['id']]=value; st.session_state.confirmed[q['id']]=True; st.rerun()
else:
    k=key_for(ans.get('answer_text',''))
    if k:
        good=(''.join(sorted(value))==''.join(sorted(k))) if isinstance(value,list) else value==k
        (st.success if good else st.error)(f"{'Correct' if good else 'Incorrect'} — answer key: {k}")
    else: st.info('Answer recorded. This format requires manual review.')
    if ans.get('answer_text'): st.markdown('**Answer from PDF**'); st.write(ans['answer_text'])
    if ans.get('explanation'):
        with st.expander('Explanation'): st.write(ans['explanation'])
left,right=st.columns(2)
with left:
    if st.button('← Previous',disabled=i==0,use_container_width=True): st.session_state.i-=1; st.rerun()
with right:
    label='Finish test' if i==len(test)-1 else 'Next question →'
    if st.button(label,type='primary',disabled=not confirmed,use_container_width=True):
        if i==len(test)-1: st.session_state.done=True
        else: st.session_state.i+=1
        st.rerun()
with st.sidebar:
    st.subheader('Question navigator')
    for j,item in enumerate(test):
        if st.button(('✓ ' if st.session_state.confirmed.get(item['id']) else '')+str(j+1),key='nav'+str(j),use_container_width=True):
            st.session_state.i=j; st.rerun()
