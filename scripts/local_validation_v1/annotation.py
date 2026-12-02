"""A real local workbench; machine candidates never become human annotations here."""
from .common import *
import cv2,av,shutil
def prepare():
    init();folder=OUT/'fixed/annotation_workbench';folder.mkdir(parents=True,exist_ok=True)
    if (folder/'human_reviews.jsonl').exists() and (folder/'tasks.json').exists():
        # The task/frame identities are part of actual human evidence. A resume
        # must not regenerate them or replace the current report with human=0.
        print('PRESERVED_REVIEWED_WORKBENCH; run manual_validation to ingest new submissions',flush=True)
        return
    video=ROOT/'pilot_v02/sources/liege/LSPIV_VideoData_BU/LSPIV_VideoData_BU/P1/BU_P1_P2490406.MOV';clips=[10,25,45];frames={};targets={round(t*25)+i:(j,i) for j,t in enumerate(clips) for i in range(6)}
    with av.open(str(video)) as c:
        for i,f in enumerate(c.decode(video=0)):
            if i in targets:
                j,k=targets[i];im=f.to_ndarray(format='gray');name=f'clip{j}_frame{k}.jpg';cv2.imencode('.jpg',im)[1].tofile(folder/name);frames.setdefault(j,[]).append(dict(file=name,time_s=float(f.pts*f.time_base),frame_index=i,shape=list(im.shape)))
            if i>max(targets):break
    tasks=[];candidate=[]
    for clip,ff in frames.items():
        ff.sort(key=lambda x:x['frame_index']);images=[cv2.imdecode(np.fromfile(folder/f['file'],np.uint8),0) for f in ff];p=cv2.goodFeaturesToTrack(images[0],maxCorners=12,qualityLevel=.03,minDistance=40);tracks=[p[:,0].copy()];valid=np.ones(len(p),bool)
        for a,b in zip(images[:-1],images[1:]):
            q,status,_=cv2.calcOpticalFlowPyrLK(a,b,p,None,winSize=(21,21),maxLevel=3);valid&=status.ravel().astype(bool);tracks.append(q[:,0].copy());p=q
        for n in range(len(p)):
            task=f'liege_{clip}_{n}';tasks.append(dict(task_id=task,clip=clip,frames=ff,automatic_candidate=[x[n].tolist() for x in tracks],status='AUTOMATIC_CANDIDATE',particle_identity='UNVERIFIED',algorithm_tracking_valid=bool(valid[n])));candidate.append(dict(task_id=task,clip=clip,status='AUTOMATIC_CANDIDATE',human_reviewer=None,identity_verified=False))
    dump(folder/'tasks.json',tasks);table(OUT/'fixed/automatic_candidate_registry.csv',candidate);shutil.copy2(ROOT/'pilot_v03/calibration/liege/camera.json',folder/'camera.json');dump(OUT/'reports/fixed_core_validation_report.json',dict(status='BLOCKED',actual_human_reviewed=0,candidate_tracks=len(tasks),source_doi='10.5281/zenodo.5254164',reference='independent human visual review required; shared geometric error remains',workbench='python -m scripts.local_validation_v1.annotation --serve',source_is_real_lab_not_field=True))
    html='''<!doctype html><meta charset="utf-8"><title>HydroFlow trajectory review</title><style>body{font:16px sans-serif;max-width:1100px;margin:auto}canvas{max-width:100%;border:1px solid #666}button,input,select{font-size:16px;margin:6px}</style><h1>HydroFlow 真实轨迹审核</h1><p>自动候选不是物质粒子真值。逐帧点击同一物体；无法确认时拒绝或标记不确定。点击图像按原始像素记录。</p><input id="reviewer" placeholder="真实审核者姓名/代号"><select id="kind"><option>MATERIAL_TRACER</option><option>STATIC_BACKGROUND</option><option>AMBIGUOUS</option></select><select id="task"></select><button onclick="frame(-1)">上一帧</button><button onclick="frame(1)">下一帧</button><span id="info"></span><canvas id="canvas"></canvas><br><button onclick="save('HUMAN_REVIEWED')">接受并保存人工坐标</button><button onclick="save('REJECTED')">拒绝</button><button onclick="save('AMBIGUOUS')">不确定</button><p id="result"></p><script>let tasks,idx=0,coords=[],image=new Image(),c=document.querySelector('canvas'),ctx=c.getContext('2d');fetch('tasks.json').then(r=>r.json()).then(t=>{tasks=t;task.innerHTML=t.map((q,i)=>`<option value="${i}">${q.task_id}</option>`).join('');task.onchange=()=>{idx=0;coords=[];draw()};draw()});function draw(){let t=tasks[+task.value];image.onload=()=>{c.width=image.width;c.height=image.height;ctx.drawImage(image,0,0);let p=coords[idx]||t.automatic_candidate[idx];ctx.strokeStyle=coords[idx]?'lime':'orange';ctx.strokeRect(p[0]-8,p[1]-8,16,16);info.textContent=`帧 ${idx+1}/6，${t.frames[idx].time_s}s，橙色仅为自动候选`};image.src=t.frames[idx].file}function frame(d){idx=Math.max(0,Math.min(5,idx+d));draw()}c.onclick=e=>{let b=c.getBoundingClientRect();coords[idx]=[(e.clientX-b.left)*c.width/b.width,(e.clientY-b.top)*c.height/b.height];draw()};async function save(status){if(!reviewer.value)return alert('填写实际审核者');if(status==='HUMAN_REVIEWED'&&coords.filter(Boolean).length<2)return alert('至少人工点击两个对应帧');let r=await fetch('/review',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({task_id:tasks[+task.value].task_id,reviewer:reviewer.value,status,material_type:kind.value,coordinates:coords})});result.textContent=await r.text()}</script>'''
    (folder/'index.html').write_text(html,encoding='utf8');print('ANNOTATION_WORKBENCH',len(tasks),'candidates; human0',flush=True)
def serve():
    from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
    import threading
    folder=OUT/'fixed/annotation_workbench';lock=threading.Lock()
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):super().__init__(*a,directory=str(folder),**kw)
        def do_POST(self):
            if self.path!='/review':self.send_error(404);return
            obj=json.loads(self.rfile.read(int(self.headers['Content-Length'])));assert obj['reviewer'].strip();assert obj['status'] in ['HUMAN_REVIEWED','REJECTED','AMBIGUOUS'];obj['actual_submission_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime());obj['source']='LOCAL_REVIEWER_SELF_ATTESTED_UI_SUBMISSION'
            with lock,(folder/'human_reviews.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(obj,ensure_ascii=False)+'\n')
            self.send_response(200);self.end_headers();self.wfile.write(b'Saved actual reviewer submission. Repeat review must be independently performed.')
    print('http://127.0.0.1:8767',flush=True);ThreadingHTTPServer(('127.0.0.1',8767),Handler).serve_forever()
if __name__=='__main__':serve() if '--serve' in sys.argv else prepare()
