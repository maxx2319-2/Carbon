import json,pytest,gui
from PySide6.QtCore import Qt,QPoint
from PySide6.QtTest import QTest
from PySide6.QtGui import QPageLayout
from test_regneark_editor import view,js,pump,app
P=r"\mathrm{Plot}\left(%s\right)"
V=r"\vec{v}=\left\lbrace1,2,3\right\rbrace"; W=r"\vec{v}=\left\lbrace1,2\right\rbrace"
REG=r"\mathrm{LinReg}\left(\left\lbrace1,2,3\right\rbrace,\left\lbrace2,4,7\right\rbrace\right)"
CASES={"2d":[P%"x^2"],"3d":[P%"x^2+t^2,Variabel=t"],"vec3":[V,P%r"\vec{v}"],"vec2":[W,P%r"\vec{v}"],"reg":[REG],"bjer":[r"BjerrumDiagram\left(4.76\right)"]}
def rows(l): return [r for r in json.loads(gui._InterpreterBridge.evaluate(None,json.dumps(l))) if r[0]!="defs"]
SOFT="if(!window._g){window._g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k){return window._g.call(this,k,{willReadFrequently:true})}};true"
def load(view,r):
    js(view,SOFT); js(view,f"setSheet({json.dumps(r)}); true"); pump(500)
def names(view): return json.loads(js(view,"JSON.stringify([...document.querySelectorAll('.axis')].map(a=>a.textContent))"))
def sheet(view): return json.loads(js(view,"JSON.stringify(getSheet())"))
def click(view,i):
    x,y=json.loads(js(view,f"(()=>{{const a=document.querySelectorAll('.axis')[{i}];a.scrollIntoView({{block:'center'}});const r=a.getBoundingClientRect();return JSON.stringify([r.left+r.width/2,r.top+r.height/2])}})()"))
    QTest.mouseClick(view.focusProxy(),Qt.LeftButton,Qt.NoModifier,QPoint(round(x),round(y))); pump(150)
def typ(view,i,text):
    click(view,i)
    assert js(view,f"document.activeElement===document.querySelectorAll('.axis')[{i}]"), js(view,"document.activeElement.outerHTML.slice(0,200)")
    QTest.keyClick(view.focusProxy(),Qt.Key_A,Qt.ControlModifier); pump(80)
    QTest.keyClicks(view.focusProxy(),text) if text else QTest.keyClick(view.focusProxy(),Qt.Key_Backspace); pump(150)
    QTest.keyClick(view.focusProxy(),Qt.Key_Return); pump(100)
@pytest.mark.parametrize("k",CASES)
def test_names(view,k):
    view.resize(800,700); r=rows(CASES[k]); assert not any(x[0]=="error" for x in r),r
    load(view,r); start=names(view); print(k,start); assert len(start)==(3 if "3" in k else 2) and all(start)
    code=json.loads(js(view,"JSON.stringify(lines().map(rawOf))"))
    typ(view,0,"Tid i s"); typ(view,1,"Fart"); want=["Tid i s","Fart",*start[2:]]
    assert names(view)==want
    assert json.loads(js(view,"JSON.stringify(lines().map(rawOf))"))==code
    js(view,f"showOutput({json.dumps(r)},lines()); true"); pump(400); assert names(view)==want
    s=sheet(view); load(view,s); assert names(view)==want; assert sheet(view)==s
    typ(view,0,""); assert names(view)[0]==start[0]
    js(view,"lines().forEach(clearOutput);true")
def test_dirty_and_old(view):
    r=rows(CASES["2d"]); load(view,r); js(view,"savedSheet=JSON.stringify(getSheet());true"); a=sheet(view)
    typ(view,0,"Tid"); assert sheet(view)!=a; typ(view,0,"x"); assert sheet(view)==a
    old=[["code","1"],["image",rows(CASES["reg"])[1][1],"","120px"],["code","2"],["plot",r[1][1],"","300px"]]
    load(view,old); assert sheet(view)[1]==old[1] or print(sheet(view)[1][2:]); g=sheet(view)[3]; assert json.loads(g[1])==json.loads(old[3][1]) and g[2:]==old[3][2:]
