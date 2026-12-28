import sys,time,json,contextlib,io,subprocess
mode,film=sys.argv[1:3];thr=float(sys.argv[3]) if len(sys.argv)>3 else None
truth=json.load(open('truth.json'));t0=time.time()
if mode=='ours':
    sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[1]/'video_lab'));import screen,os
    os.makedirs('out',exist_ok=True)
    d,r=screen.analyse(film,'out',threshold=int(thr or 1),budget=0)
    hits=[json.loads(l) for l in open(d/'frames.jsonl')];hits=[h['from_s'] for h in hits if h['hits']]
elif mode=='blocks':
    # набросок быстрого прохода: среднее отличие по клеткам 8x8 от последнего принятого состояния
    import cv2,numpy as np
    c=cv2.VideoCapture(film);fps=c.get(5);ref=None;hits=[];n=0
    while True:
        ok,f=c.read()
        if not ok:break
        g=cv2.resize(f,(f.shape[1]//8,f.shape[0]//8),interpolation=cv2.INTER_AREA).astype(np.int16)
        if ref is not None and np.abs(g-ref).max()>=thr: hits.append(n/fps);ref=g
        elif ref is None: ref=g
        n+=1
else:
    from scenedetect import open_video,SceneManager;import scenedetect.detectors as D
    k={'content':lambda:D.ContentDetector(threshold=thr or 27.,min_scene_len=1),'adaptive':lambda:D.AdaptiveDetector(min_scene_len=1,adaptive_threshold=thr or 3.),'hash':lambda:D.HashDetector(min_scene_len=1,threshold=thr or .395),'hist':lambda:D.HistogramDetector(min_scene_len=1,threshold=thr or .05)}[mode]
    v=open_video(film);m=SceneManager();m.auto_downscale=False
    m.add_detector(k());m.detect_scenes(v,show_progress=False);hits=[c[0].seconds if hasattr(c[0],'seconds') else c[0].get_seconds() for c in m.get_scene_list()[1:]]
dt=time.time()-t0
near=lambda h,t:abs(h-t)<=.11
found=[any(near(h,e['t']) for h in hits) for e in truth]
false=[h for h in hits if not any(near(h,e['t']) for e in truth)]
cur=sum(67.9<=h<=72.1 for h in false)
print(f"{mode:8} {film:9} порог {thr or 'обычный'}: крупные {sum(f for f,e in zip(found,truth) if e['big'])}/3, мелкие {sum(f for f,e in zip(found,truth) if not e['big'])}/11, курсор {cur}, лишние {len(false)-cur}, {dt:.1f} с; пропущено: {', '.join(e['name'] for f,e in zip(found,truth) if not f) or 'ничего'}")
