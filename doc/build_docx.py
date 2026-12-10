# -*- coding: utf-8 -*-
import os,re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT=os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
SRC=os.path.join(ROOT,'doc','项目文档素材.md')
OUT=os.path.join(ROOT,'南开空运-课程项目设计文档.docx')

doc=Document()
sec=doc.sections[0]
sec.page_width=Cm(21); sec.page_height=Cm(29.7)
sec.left_margin=Cm(3.0);sec.right_margin=Cm(2.5)
sec.top_margin=Cm(2.54); sec.bottom_margin=Cm(2.54)
sec.different_first_page_header_footer=True

def set_font(run,name='宋体',size=None,bold=None,color=None):
    if name=='宋体':
        run.font.name='Times New Roman'; east='宋体'
    elif name=='Consolas':
        run.font.name='Consolas'; east='宋体'
    elif name=='微软雅黑':
        run.font.name='Microsoft YaHei'; east='微软雅黑'
    else:
        run.font.name=name; east=name
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),east)
    if size: run.font.size=Pt(size)
    if bold is not None: run.font.bold=bold
    if color: run.font.color.rgb=RGBColor(*color)

# 样式
normal=doc.styles['Normal']
normal.font.name='Times New Roman'; normal.font.size=Pt(12)
normal._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
normal.paragraph_format.line_spacing=1.5
normal.paragraph_format.space_before=Pt(0)
normal.paragraph_format.space_after=Pt(0)
normal.paragraph_format.first_line_indent=Cm(0.85)

heads={'Heading 1':(16,18,12),'Heading 2':(14,12,6),'Heading 3':(12,8,4)}
for name,(size,before,after) in heads.items():
    st=doc.styles[name]
    st.font.name='Microsoft YaHei'; st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'微软雅黑')
    st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor(0,0,0)
    st.paragraph_format.space_before=Pt(before); st.paragraph_format.space_after=Pt(after)
    st.paragraph_format.first_line_indent=Cm(0)
    st.paragraph_format.keep_with_next=True
    st.paragraph_format.line_spacing=1.3

def shade(cell,color):
    tcPr=cell._tc.get_or_add_tcPr()
    shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),color); tcPr.append(shd)

def borders(table,sz=4,color='808080'):
    tbl=table._tbl; tblPr=tbl.tblPr
    b=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz))
        e.set(qn('w:space'),'0'); e.set(qn('w:color'),color); b.append(e)
    tblPr.append(b)

def field(par,instr,placeholder='1'):
    r=par.add_run(); fc=OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'),'begin'); r._r.append(fc)
    r2=par.add_run(); it=OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve'); it.text=instr; r2._r.append(it)
    r3=par.add_run(); fc2=OxmlElement('w:fldChar'); fc2.set(qn('w:fldCharType'),'separate'); r3._r.append(fc2)
    r4=par.add_run(placeholder)
    r5=par.add_run(); fc3=OxmlElement('w:fldChar'); fc3.set(qn('w:fldCharType'),'end'); r5._r.append(fc3)

# 封面
for _ in range(3): doc.add_paragraph()
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('课程项目设计文档'); set_font(r,'微软雅黑',13,True,(90,90,90)); p.paragraph_format.space_after=Pt(18)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('南开空运 · 八里台'); set_font(r,'微软雅黑',28,True,(20,20,20)); p.paragraph_format.space_after=Pt(8)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('南开八里台迷你无人机调度'); set_font(r,'微软雅黑',16,True,(60,60,60)); p.paragraph_format.space_after=Pt(30)
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('— 低空经济 × 具身智能 × 校园配送 —'); set_font(r,'宋体',10.5,False,(120,120,120)); p.paragraph_format.space_after=Pt(60)

info=[('课程名称',''),('项目名称','南开空运 · 八里台'),('组　　号',''),('小组成员',''),('指导教师',''),('完成日期','2026 年 12 月')]
tbl=doc.add_table(rows=len(info),cols=2); tbl.alignment=WD_TABLE_ALIGNMENT.CENTER
tbl.autofit=False
for i,(k,v) in enumerate(info):
    tbl.columns[0].width=Cm(4.2); tbl.columns[1].width=Cm(7.5)
    c0,c1=tbl.rows[i].cells
    c0.width=Cm(4.2); c1.width=Cm(7.5)
    p0=c0.paragraphs[0]; p0.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    r=p0.add_run(k+'：'); set_font(r,'宋体',12,False,(50,50,50))
    p1=c1.paragraphs[0]
    r=p1.add_run(v); set_font(r,'宋体',12,False,(30,30,30))
    for c in (c0,c1): c.paragraphs[0].paragraph_format.first_line_indent=Cm(0)
    tcPr=c1._tc.get_or_add_tcPr(); tb=OxmlElement('w:tcBorders')
    bt=OxmlElement('w:bottom'); bt.set(qn('w:val'),'single'); bt.set(qn('w:sz'),'6'); bt.set(qn('w:space'),'0'); bt.set(qn('w:color'),'000000'); tb.append(bt); tcPr.append(tb)
# 去掉封面表格边框
borders(tbl,0,'FFFFFF')

for _ in range(6): doc.add_paragraph()
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('南开大学 · 2026'); set_font(r,'宋体',9,False,(130,130,130))
doc.add_page_break()

# 目录
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=p.add_run('目　　录'); set_font(r,'微软雅黑',18,True,(0,0,0)); p.paragraph_format.space_after=Pt(14)
p=doc.add_paragraph(); p.paragraph_format.first_line_indent=Cm(0)
field(p,'TOC \\o "1-2" \\h \\z \\u','右键“更新域”生成目录')
p.paragraph_format.space_after=Pt(6)
doc.add_page_break()

# 页眉页脚
sec=doc.sections[0]
hp=sec.header.paragraphs[0]; hp.alignment=WD_ALIGN_PARAGRAPH.RIGHT
r=hp.add_run('南开空运 · 八里台｜课程项目设计文档'); set_font(r,'宋体',8,False,(140,140,140))
fp=sec.footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=fp.add_run('第 '); set_font(r,'宋体',9,False,(90,90,90))
field(fp,' PAGE ')
r=fp.add_run(' 页'); set_font(r,'宋体',9,False,(90,90,90))

# 解析 markdown
lines=open(SRC,encoding='utf-8').read().splitlines()
start=next(i for i,l in enumerate(lines) if l.strip()=='## 摘要')
lines=lines[start:]
i=0
def add_inline(p,text,size=12,color=None,bold_all=False):
    parts=re.split(r'(\*\*[^*]+\*\*|`[^`]+`)',text)
    for part in parts:
        if not part: continue
        if part.startswith('**') and part.endswith('**'):
            r=p.add_run(part[2:-2]); set_font(r,'宋体',size,True,color)
        elif part.startswith('`') and part.endswith('`'):
            r=p.add_run(part[1:-1]); set_font(r,'Consolas',size-1,False,(70,70,70))
        else:
            r=p.add_run(part); set_font(r,'宋体',size,bold_all,color)

def add_body(text):
    p=doc.add_paragraph()
    p.paragraph_format.first_line_indent=Cm(0.85)
    p.paragraph_format.space_after=Pt(3)
    add_inline(p,text)
    return p

# 解析 markdown
lines=open(SRC,encoding='utf-8').read().splitlines()
start=next(i for i,l in enumerate(lines) if l.strip()=='## 摘要')
lines=lines[start:]
i=0
def add_body(text,style=None,indent=True,space_after=3):
    p=doc.add_paragraph()
    p.paragraph_format.first_line_indent=Cm(0.74) if indent else Cm(0)
    p.paragraph_format.space_after=Pt(space_after)
    parts=re.split(r'(\*\*[^*]+\*\*|`[^`]+`)',text)
    for part in parts:
        if not part: continue
        if part.startswith('**') and part.endswith('**'):
            r=p.add_run(part[2:-2]); set_font(r,'宋体',10.5,True)
        elif part.startswith('`') and part.endswith('`'):
            r=p.add_run(part[1:-1]); set_font(r,'Consolas',9.5,False,(60,60,60))
        else:
            r=p.add_run(part); set_font(r,'宋体',10.5)
    return p

while i < len(lines):
    line=lines[i]; s=line.strip()
    if not s or s=='---':
        i+=1; continue
    if s.startswith('![') and '](' in s:
        m=re.match(r'!\[(.*?)\]\((.*?)\)',s)
        cap,path=m.group(1),m.group(2)
        img=os.path.join(ROOT,path)
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.space_before=Pt(6); p.paragraph_format.keep_with_next=True
        run=p.add_run(); base=os.path.basename(img)
        wmap={'main2.png':15.2,'mode.png':14,'arch3.png':13.5,'themes.png':15.2,'home_shop.png':13,
              'types.png':14,'shop2c.png':13,'unlock.png':9.5,'hub.png':10.5,'dispatch.png':14,'fig_growth.png':15.2,'fig_fleet.png':15.2,'fig_events.png':15.2,
              'overload.png':11,'incident.png':11,'reward_pick.png':9,'reward_receipt.png':7.2}
        if base.startswith('event_'): w=9.5
        else: w=wmap.get(base,13.5)
        run.add_picture(img,width=Cm(w))
        cp=doc.add_paragraph(); cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.first_line_indent=Cm(0); cp.paragraph_format.space_after=Pt(10); cp.paragraph_format.keep_together=True
        r=cp.add_run(cap); set_font(r,'宋体',10.5,False,(50,50,50))
        i+=1; continue
    if s.startswith('## '):
        text=s[3:].strip()
        if '参考文献' in text:
            doc.add_page_break()
        doc.add_heading(text,level=1)
        i+=1; continue
    if s.startswith('### '):
        doc.add_heading(s[4:].strip(),level=2); i+=1; continue
    if s.startswith('#### '):
        doc.add_heading(s[5:].strip(),level=3); i+=1; continue
    if s.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].strip().startswith('|'):
            row=[c.strip() for c in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-{2,}:?',c) for c in row):
                rows.append(row)
            i+=1
        if rows:
            ncol=max(len(r) for r in rows)
            table=doc.add_table(rows=len(rows),cols=ncol)
            table.alignment=WD_TABLE_ALIGNMENT.CENTER
            borders(table)
            table.autofit=True
            for ri,row in enumerate(rows):
                for ci in range(ncol):
                    cell=table.rows[ri].cells[ci]
                    txt=row[ci] if ci<len(row) else ''
                    p=cell.paragraphs[0]; p.paragraph_format.first_line_indent=Cm(0)
                    p.paragraph_format.space_after=Pt(1); p.paragraph_format.line_spacing=1.15
                    r=p.add_run(txt)
                    if ri==0: set_font(r,'微软雅黑',10.5,True)
                    else: set_font(r,'宋体',10.5)
                    if ri==0: shade(cell,'EFEFEF')
                    p.paragraph_format.keep_with_next=(ri<len(rows)-1)
                trPr=table.rows[ri]._tr.get_or_add_trPr(); cs=OxmlElement('w:cantSplit'); trPr.append(cs)
            doc.add_paragraph().paragraph_format.space_after=Pt(2)
        continue
    if s.startswith('> '):
        p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(0.5); p.paragraph_format.right_indent=Cm(0.3)
        p.paragraph_format.first_line_indent=Cm(0); p.paragraph_format.space_before=Pt(4)
        p.paragraph_format.space_after=Pt(6); p.paragraph_format.line_spacing=1.35
        pPr=p._p.get_or_add_pPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),'F4F4F4'); pPr.append(shd)
        add_inline(p,s[2:],10.5,(50,50,50))
        i+=1; continue
    if s.startswith('- '):
        p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.space_after=Pt(2)
        add_inline(p,s[2:])
        i+=1; continue
    if re.match(r'^\d+\.\s+',s):
        p=doc.add_paragraph(); p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.left_indent=Cm(0.74); p.paragraph_format.space_after=Pt(2)
        add_inline(p,s)
        i+=1; continue
    if s.startswith('```'):
        i+=1; code=[]
        while i<len(lines) and not lines[i].strip().startswith('```'):
            code.append(lines[i]); i+=1
        i+=1
        p=doc.add_paragraph(); p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.left_indent=Cm(0.4); p.paragraph_format.line_spacing=1.15
        r=p.add_run('\n'.join(code)); set_font(r,'Consolas',9)
        pPr=p._p.get_or_add_pPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),'F5F5F5'); pPr.append(shd)
        continue
    add_body(s)
    i+=1

# 更新域
settings=doc.settings.element
up=OxmlElement('w:updateFields'); up.set(qn('w:val'),'true'); settings.append(up)
doc.core_properties.title='南开空运·八里台：校园低空物流调度仿真'
doc.core_properties.subject='南开八里台迷你无人机调度 · 课程项目设计文档'
doc.core_properties.author='课程项目组'
doc.core_properties.keywords='低空经济;具身智能;无人机物流;调度仿真'
doc.core_properties.comments='由项目源码与运行截图整理'
doc.save(OUT)
print('saved',OUT,os.path.getsize(OUT))
