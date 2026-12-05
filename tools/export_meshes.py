"""중간 프로토타입 CAD(tcb_cad.build)를 웹 디지털 트윈용 메시로 변환.

사용: <cad-env python> tools/export_meshes.py <tcb_cad.py가 있는 폴더> <출력 js>
- ALIGN 자세(zt=ZT_SAFE, carriage_x=0, optics_x=0)를 기준 자세로 테셀레이션한다.
- zt / carriage_x / optics_x를 각각 +10 mm 바꾼 조립을 다시 만들어, 바운딩 박스가 따라 움직이는
  부품을 'z' / 'x' / 'optics' 이동 그룹으로 자동 분류한다(수동 분류 오류 방지).
- 출력: window.TCB_MESH = {parts:[{n,g,m,c,b,p,i}], ref:{...}}  (p: Int16 양자화 좌표 base64, i: Uint32 인덱스 base64)
  file:// 에서도 열리도록 classic <script>로 읽는 JS 파일로 저장한다.
"""
import sys, json, base64, struct
from pathlib import Path
import numpy as np

src = Path(sys.argv[1]); out = Path(sys.argv[2])
sys.path.insert(0, str(src))
import tcb_params as P
# 이 PC의 OCP 빌드에는 VTK 시각화 모듈이 없다. 테셀레이션에는 필요 없으므로 cadquery import 전에 자리표시자를 넣는다.
import OCP.IVtkOCC as _ivtk, OCP.IVtkVTK as _ivtk2
for _m, _n in ((_ivtk, 'IVtkOCC_Shape'), (_ivtk, 'IVtkOCC_ShapeMesher'), (_ivtk2, 'IVtkVTK_ShapeData')):
    if not hasattr(_m, _n):
        setattr(_m, _n, type(_n, (), {}))
import tcb_cad as C
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location

REF = dict(zt=P.ZT_SAFE, carriage_x=0.0, optics_x=0.0)
D = 10.0

def bb(p):
    b = p['shape'].val().BoundingBox()
    return np.array([b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax])

base = C.build(**REF)
probe = {k: C.build(**{**REF, k: REF[k] + D}) for k in ('zt', 'carriage_x', 'optics_x')}
axis_of = {'zt': ('z', 2), 'carriage_x': ('x', 0), 'optics_x': ('optics', 0)}

def tess(shape, lin=0.25, ang=0.35):
    s = shape.val().wrapped
    BRepMesh_IncrementalMesh(s, lin, False, ang, True)
    P_, I_ = [], []
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            o = len(P_)
            for k in range(1, tri.NbNodes() + 1):
                q = tri.Node(k).Transformed(tr)
                P_.append((q.X(), q.Y(), q.Z()))
            rev = f.Orientation() == TopAbs_REVERSED
            for k in range(1, tri.NbTriangles() + 1):
                a, b_, c = tri.Triangle(k).Get()
                I_.append((o + a - 1, o + c - 1, o + b_ - 1) if rev else (o + a - 1, o + b_ - 1, o + c - 1))
        ex.Next()
    return np.array(P_, dtype=np.float64), np.array(I_, dtype=np.uint32)

parts, stats = [], dict(tris=0, verts=0)
for name, p in base.items():
    motion = 'fixed'
    for k, (lab, ax) in axis_of.items():
        if name not in probe[k]:
            continue
        d = bb(probe[k][name]) - bb(p)
        if abs(d[ax] - D) < 1e-3 and abs(d[ax + 3] - D) < 1e-3:
            motion = lab
    V, I = tess(p['shape'])
    if len(I) == 0:
        continue
    lo, hi = V.min(0), V.max(0)
    span = np.maximum(hi - lo, 1e-6)
    q = np.round((V - lo) / span * 65534 - 32767).astype(np.int16)
    parts.append(dict(n=name, g=p['group'], m=motion, mat=p['mat'], src=p['src'], pn=p['part_no'], note=p['note'],
                      c=[round(x, 3) for x in p['color']], b=[*map(float, lo), *map(float, span)],
                      p=base64.b64encode(q.tobytes()).decode(), i=base64.b64encode(I.astype(np.uint32).tobytes()).decode()))
    stats['tris'] += len(I); stats['verts'] += len(V)

ref = dict(ZT_SAFE=P.ZT_SAFE, ZT_BOND=P.ZT_BOND, ZT_MAX=P.ZT_MAX, X_STROKE=P.X_AXIS['stroke'], OPT_STROKE=P.OPTICS['stroke'],
           Z_SUB_TOP=P.Z_SUB_TOP, DIE=P.DIE, SUBSTRATE=P.SUBSTRATE, DIE_TRAY_OFFSET_X=P.DIE_TRAY_OFFSET_X,
           cover=list(C.COVER_PARTS), note=C.NOTE)
out.write_text('window.TCB_MESH=' + json.dumps(dict(parts=parts, ref=ref), ensure_ascii=False, separators=(',', ':')) + ';', encoding='utf-8')
from collections import Counter
print(json.dumps(dict(n=len(parts), **stats, motion=Counter(x['m'] for x in parts), mb=round(out.stat().st_size / 1e6, 2)), ensure_ascii=False))
print('moving:', {m: [x['n'] for x in parts if x['m'] == m] for m in ('z', 'x', 'optics')})
