"""Connected crossword placement with intersection and adjacency checks."""
import random

def build_crossword(terms,seed=17):
    rng=random.Random(seed);N=23
    words=sorted([x['word'].upper() for x in terms],key=len,reverse=True)
    clues={x['word'].upper():x['clue'] for x in terms}
    def valid(g,w,r,c,dr,dc):
        if min(r,c)<0 or r+dr*(len(w)-1)>=N or c+dc*(len(w)-1)>=N:return -1
        for rr,cc in [(r-dr,c-dc),(r+dr*len(w),c+dc*len(w))]:
            if g.get((rr,cc)):return -1
        hits=0
        for k,ch in enumerate(w):
            p=(r+dr*k,c+dc*k);old=g.get(p)
            if old:
                if old!=ch:return -1
                hits+=1
            else:
                for q in [(p[0]+dc,p[1]+dr),(p[0]-dc,p[1]-dr)]:
                    if g.get(q):return -1
        return hits
    def search(g,placed,remaining):
        if not remaining:return g,placed
        for w in remaining:
            cand=[]
            for p,ch in list(g.items()):
                for k,letter in enumerate(w):
                    if ch!=letter:continue
                    for dr,dc in [(0,1),(1,0)]:
                        r,c=p[0]-dr*k,p[1]-dc*k;hits=valid(g,w,r,c,dr,dc)
                        if hits>0:cand.append((hits,rng.random(),r,c,dr,dc))
            for _,__,r,c,dr,dc in sorted(cand,reverse=True)[:28]:
                ng=dict(g)
                for k,ch in enumerate(w):ng[r+dr*k,c+dc*k]=ch
                found=search(ng,placed+[{'word':w,'r':r,'c':c,'dr':dr,'dc':dc}], [v for v in remaining if v!=w])
                if found:return found
        return None
    w=words[0];r=N//2;c=(N-len(w))//2;g={(r,c+k):ch for k,ch in enumerate(w)}
    result=search(g,[{'word':w,'r':r,'c':c,'dr':0,'dc':1}],words[1:])
    if result is None:raise ValueError('Could not place every crossword word')
    g,placed=result;r0=min(x[0] for x in g);c0=min(x[1] for x in g);r1=max(x[0] for x in g);c1=max(x[1] for x in g)
    for p in placed:p['r']-=r0;p['c']-=c0
    starts=sorted(set((p['r'],p['c']) for p in placed));numbers={p:i+1 for i,p in enumerate(starts)}
    for p in placed:p['number']=numbers[p['r'],p['c']];p['clue']=clues[p['word']]
    grid=[[g.get((r+r0,c+c0),'') for c in range(c1-c0+1)] for r in range(r1-r0+1)]
    data={'grid':grid,'placements':sorted(placed,key=lambda p:(p['number'],p['dr']))}
    validate_crossword(data,words)
    return data

def validate_crossword(data,words=None):
    grid=data['grid'];ps=data['placements']
    if words is not None:assert sorted(p['word'] for p in ps)==sorted(words)
    for p in ps:
        got=''.join(grid[p['r']+p['dr']*k][p['c']+p['dc']*k] for k in range(len(p['word'])))
        assert got==p['word'],(got,p)
    # Each word is connected to the rest through at least one shared cell.
    cells=[{(p['r']+p['dr']*k,p['c']+p['dc']*k) for k in range(len(p['word']))} for p in ps]
    reached={0}
    while True:
        more={j for i in reached for j in range(len(cells)) if cells[i]&cells[j]};new=reached|more
        if new==reached:break
        reached=new
    assert len(reached)==len(cells)
