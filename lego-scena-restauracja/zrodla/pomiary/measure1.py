import cv2, numpy as np, json
R='/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
W,H=944,530
res=[]; dbg=[]
for n in range(0,49):
    im=cv2.imread(R % (n+1)); hsv=cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h,s,v=[hsv[...,i].astype(int) for i in range(3)]
    skin=((h>=14)&(h<=30)&(s>=170)&(v>=110)).astype(np.uint8)
    skin=cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3,3),np.uint8))
    nlab, lab, st, cen = cv2.connectedComponentsWithStats(skin)
    comps=[(st[i,cv2.CC_STAT_AREA], i) for i in range(1,nlab) if st[i,cv2.CC_STAT_AREA]>600]
    # face: largest component whose bbox is roughly square and in upper 70%
    face=None
    for a,i in sorted(comps, reverse=True):
        x,y,w,hh,_=st[i]
        if 0.6<w/max(hh,1)<1.8 and cen[i][1]<H*0.7 and a>8000:
            face=i; break
    fx,fy,fw,fh,_=st[face]
    # eyes: dark compact holes inside face bbox (upper part)
    sub=(lab[fy:fy+fh, fx:fx+fw]!=face).astype(np.uint8)
    dark=((v[fy:fy+fh, fx:fx+fw]<90)).astype(np.uint8)&sub
    k, l2, s2, c2 = cv2.connectedComponentsWithStats(dark)
    cand=[]
    for j in range(1,k):
        x,y,w,hh,a=s2[j]
        if 25<a<900 and 0.45<w/max(hh,1)<2.2 and y+hh<fh*0.75 and x>2 and x+w<fw-2 and y>2:
            fill=a/(w*hh)
            if fill>0.45: cand.append((c2[j][0]+fx, c2[j][1]+fy, a))
    eyes=None; best=1e9
    for i in range(len(cand)):
        for j in range(i+1,len(cand)):
            (x1,y1,a1),(x2,y2,a2)=cand[i],cand[j]
            dx=abs(x2-x1); dy=abs(y2-y1)
            if 0.18*fw<dx<0.6*fw and dy<0.25*dx:
                score=abs(a1-a2)/max(a1,a2)+dy/dx+abs((x1+x2)/2-(fx+fw/2))/fw
                if score<best: best=score; eyes=sorted([(x1,y1),(x2,y2)])
    hands=[]
    for a,i in comps:
        if i==face: continue
        hands.append(dict(c=[float(cen[i][0]),float(cen[i][1])], area=int(a), bbox=[int(t) for t in st[i][:4]]))
    res.append(dict(n=n, face=[int(fx),int(fy),int(fw),int(fh)], eyes=eyes and [[float(a),float(b)] for a,b in eyes], hands=hands))
    vis=im.copy()
    cv2.rectangle(vis,(fx,fy),(fx+fw,fy+fh),(0,255,0),2)
    if eyes:
        for e in eyes: cv2.circle(vis,(int(e[0]),int(e[1])),6,(255,0,255),2)
    for hd in hands: cv2.circle(vis,(int(hd['c'][0]),int(hd['c'][1])),10,(0,0,255),3)
    cv2.putText(vis,str(n),(10,40),cv2.FONT_HERSHEY_SIMPLEX,1.2,(255,255,0),3)
    dbg.append(cv2.resize(vis,(314,176)))
json.dump(res, open('shot1_meas.json','w'))
rows=[np.hstack(dbg[i:i+7]+[np.zeros_like(dbg[0])]*(7-len(dbg[i:i+7]))) for i in range(0,49,7)]
cv2.imwrite('shot1_meas.jpg', np.vstack(rows))
for r in res: print(r['n'], r['face'], 'eyes', r['eyes'] and [[round(a) for a in e] for e in r['eyes']], 'hands', [ (round(h['c'][0]),round(h['c'][1]),h['area']) for h in r['hands']])
