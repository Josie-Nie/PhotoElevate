"""Multi-scale subject proposals and frozen GAIC reranking."""
import math
import numpy as np


def overlap(box, other):
    """Fraction of the other detection inside a proposed frame."""
    x,y,r,b = box
    l,t,u,v = other
    return max(0,min(r,u)-max(x,l))*max(0,min(b,v)-max(y,t))/((u-l)*(v-t))


def proposals(size, subject, ratio, ratios):
    w,h = size
    x,y,r,b = subject.box
    cx,cy = (x+r)/2,(y+b)/2
    if ratio == "auto":
        g = math.gcd(w,h)
        shapes = [(w//g,h//g),(3,4),(4,3),(1,1),(3,2),(4,5),(16,9)]
    else:
        shapes = [ratios[ratio]]
    boxes = {}
    for a,d in shapes:
        limit = min(w//a,h//d)
        if not limit:
            continue
        # Include several feasible scales even for narrow fixed-ratio crops.
        units = {min(limit,max(1,round(math.sqrt(w*h*fraction/(a*d)))))
                 for fraction in (.15,.23,.34,.48,.65,.82,1.)}
        if ratio != "auto" and len(units)<4:
            units.update(max(1,round(limit*f)) for f in (.72,.82,.92))
        for unit in sorted(units):
            dx,dy = unit*a,unit*d
            if min(dx,dy)<min(256,min(size),limit*min(a,d)) or (ratio=="auto" and dx*dy<.14*w*h and unit<limit):
                continue
            for fx in (1/3,.5,2/3):
                for fy in (.24,1/3,.5,2/3):
                    i = min(w-dx,max(0,round(cx-fx*dx)))
                    j = min(h-dy,max(0,round(cy-fy*dy)))
                    boxes[(i,j,i+dx,j+dy)] = None
    return list(boxes)


def rule_score(box, subject, others, size, protect):
    w,h = size
    l,t,u,v = box
    dx,dy = u-l,v-t
    x,y,r,b = subject.box
    visible = overlap(box,subject.box)
    if visible < (.999 if protect else .72):
        return None
    margin = min((x-l)/dx,(u-r)/dx,(y-t)/dy,(v-b)/dy)
    if protect and margin<.025:
        # Avoid squeezing the subject against a newly created edge.
        if any(gap<.025 and changed for gap,changed in (
            ((x-l)/dx,l>0),((u-r)/dx,u<w),((y-t)/dy,t>0),((v-b)/dy,v<h))):
            return None
    cx,cy = (x+r)/2,(y+b)/2
    fx,fy = (cx-l)/dx,(cy-t)/dy
    distance = min(math.hypot(fx-a,fy-d) for a in (1/3,.5,2/3) for d in (1/3,.5,2/3))
    placement = max(0,1-5*distance)
    scale = max((r-x)/dx,(b-y)/dy)
    framing = math.exp(-((scale-.34)/.28)**2)
    central = max(0,1-math.hypot(cx/w-.5,cy/h-.5)*1.8)
    prominence = min(1,math.sqrt((r-x)*(b-y)/(w*h))/.14)
    priority = .45*central+.35*prominence+.2*subject.confidence
    clutter = 0
    for obj in others:
        if obj is subject or overlap(subject.box,obj.box)>.8:
            continue
        fraction = overlap(box,obj.box)
        if fraction:
            clutter += obj.confidence*(.55+.45*fraction)
    simplicity = math.exp(-1.8*clutter)
    quality = min(1,min(dx,dy)/min(720,w,h))
    return (.24*priority+.16*placement+.18*framing+.29*simplicity+
            .08*quality+.05*visible)


def select(image, objects, ratio, ratios, protect, scorer, variant):
    if not objects:
        return None
    pool = {}
    for subject in objects[:8]:
        for box in proposals(image.size,subject,ratio,ratios):
            value = rule_score(box,subject,objects,image.size,protect)
            if value is not None:
                pool[box] = max(value,pool.get(box,-1))
    if not pool:
        return None
    boxes = sorted(pool,key=pool.get,reverse=True)[:64]
    scores = scorer.score(image,boxes)[0][variant]
    # Bound the influence of the GAIC model outside its training scale range.
    aesthetic = .5+.5*np.tanh((scores-3.5)/1.0)
    combined = .72*np.array([pool[k] for k in boxes])+.28*aesthetic
    i = int(combined.argmax())
    return boxes[i],float(combined[i]),len(boxes)
