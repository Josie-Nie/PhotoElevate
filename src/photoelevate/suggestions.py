"""Subject-locked recommendations with diversity in scale and placement."""
from .detection import Subject
from .recompose import proposals, rule_score, select, overlap
from .smart_crop import RATIOS
from .pipeline import iou
import numpy as np


def anchor(size, objects, point):
    w,h = size
    x,y = point
    hits = [o for o in objects if o.box[0]<=x<o.box[2] and o.box[1]<=y<o.box[3]]
    if hits:
        return min(hits,key=lambda o: area(o.box)), "Detected subject"
    # An undetected landmark can still be framed around a user-supplied point.
    pad = max(1,round(min(size)*.05))
    return Subject((max(0,x-pad),max(0,y-pad),min(w,x+pad+1),min(h,y+pad+1)),1,0),"Focus point"


def area(box):
    x,y,r,b = box
    return (r-x)*(b-y)


def alternatives(image, subject, objects, ratio, protect, scorer, variant, point=None, first=None):
    pool = {}
    for box in proposals(image.size,subject,ratio,RATIOS):
        x,y,r,b = box
        if point and not (x<=point[0]<r and y<=point[1]<b):
            continue
        rule = rule_score(box,subject,objects,image.size,protect)
        if rule is not None:
            if point and subject.label:
                # A deliberate selection prioritizes separation from other subjects.
                clutter = sum(o.confidence*overlap(box,o.box) for o in objects
                              if o is not subject and overlap(subject.box,o.box)<.8)
                rule -= .17*min(2,clutter)
            pool[box] = rule
    if not pool:
        return []
    # Keep representatives of different scales before the expensive CNN pass.
    ordered = sorted(pool,key=pool.get,reverse=True)
    boxes = ordered[:32]
    for box in ordered[32:]:
        if len(boxes)>=64:
            break
        if all(iou(box,other)<.85 for other in boxes):
            boxes.append(box)
    scores = scorer.score(image,boxes)[0][variant]
    combined = .72*np.array([pool[b] for b in boxes])+.28*(.5+.5*np.tanh(scores-3.5))
    chosen = [first if first in pool else boxes[int(combined.argmax())]]
    while len(chosen)<3:
        options = []
        for box,score in zip(boxes,combined):
            similarity = max(iou(box,b) for b in chosen)
            if similarity < .90:
                options.append((score-.30*similarity,box))
        if not options:
            break
        chosen.append(max(options)[1])
    return chosen


def suggest(cropper, image, ratio, protect, point):
    objects = cropper.detect(image)
    first = None
    if point is not None:
        subject,note = anchor(image.size,objects,point)
    else:
        result = select(image,objects,ratio,RATIOS,protect,cropper.scorer,cropper.variant)
        if result is None:
            if not objects:
                rec = cropper.recommend(image,ratio,"conservative",protect)
                return [rec.box],"Smart Crop - click to choose a subject"
            return [(0,0,*image.size)],"No safe crop - try Auto"
        first = result[0]
        subject = max(objects[:8],key=lambda o: (
            rule_score(first,o,objects,image.size,protect) or -1))
        note = "Auto subject"
    choices = alternatives(image,subject,objects,ratio,protect,cropper.scorer,
                           cropper.variant,point,first)
    if not choices:
        return [(0,0,*image.size)],"No safe crop - try Auto"
    return choices,note
