import os, re, shutil
from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.ns import qn

SRC = r'D:/35018/app/WorkBuddy工作区/2026-11-10-09-51-53/nankai-drone-game/南开空运-课程项目设计文档_合并版.docx'
OUT = r'D:/35018/app/WorkBuddy工作区/2026-11-10-09-51-53/nankai-drone-game/doc/tex_build'
MEDIA = os.path.join(OUT, 'media')
doc = Document(SRC)

# ---------- helpers ----------
def esc(s):
    # protect URLs
    urls = []
    def hold(m):
        urls.append(m.group(0)); return f'@@URL{len(urls)-1}@@'
    s = re.sub(r'https?://[^\s，。；、）)】]+', hold, s)
    s = s.replace('\\', r'\textbackslash{}')
    for a,b in [('&',r'\&'),('%',r'\%'),('$',r'\$'),('#',r'\#'),('_',r'\_'),('{',r'\{'),('}',r'\}'),('~',r'\textasciitilde{}'),('^',r'\textasciicircum{}')]:
        s = s.replace(a,b)
    s = s.replace('<', r'\textless{}').replace('>', r'\textgreater{}')
    s = s.replace(r'\textbackslash{}\{\}', r'\textbackslash{}\allowbreak{}')
    s = s.replace('☑', r'\checkmark{}').replace('☐', r'$\square$')
    for i,u in enumerate(urls):
        s = s.replace(f'@@URL{i}@@', r'\url{' + u + '}')
    return s

def cell_text(cell):
    parts=[]
    for p in cell.paragraphs:
        t=p.text.strip()
        if t: parts.append(esc(t))
    return r'\newline '.join(parts)

def is_bullet(p):
    pPr = p._p.pPr
    return pPr is not None and pPr.numPr is not None

def image_rid(p):
    blips = p._p.xpath('.//a:blip')
    if not blips: return None
    return blips[0].get(qn('r:embed'))

def save_image(p, rid, idx):
    part = p.part.related_parts[rid]
    ext = os.path.splitext(str(part.partname))[1].lower()
    if ext not in ('.png','.jpg','.jpeg','.gif','.bmp'):
        ext='.png'
    fn=f'fig{idx}{ext}'
    with open(os.path.join(MEDIA,fn),'wb') as f: f.write(part.blob)
    return fn

def heading_level(p):
    n=(p.style.name or '').lower()
    if n.startswith('heading 1') or n in ('标题 1','标题1'): return 1
    if n.startswith('heading 2') or n in ('标题 2','标题2'): return 2
    if n.startswith('heading 3') or n in ('标题 3','标题3'): return 3
    return 0

# ---------- collect body elements ----------
body = doc.element.body
items=[]
for child in body.iterchildren():
    if child.tag == qn('w:p'):
        items.append(('p', Paragraph(child, doc)))
    elif child.tag == qn('w:tbl'):
        items.append(('t', Table(child, doc)))

# locate start at 摘要 heading (skip cover/TOC)
start=0
for i,(kind,obj) in enumerate(items):
    if kind=='p' and heading_level(obj)==1 and obj.text.strip()=='摘要':
        start=i; break

# ---------- build LaTeX body ----------
out=[]
fig_no=0
table_no=0
first_h1=True
i=start
while i < len(items):
    kind,obj=items[i]
    if kind=='t':
        table_no+=1
        # skip cover table (first table with 课程名称)
        if any('课程名称' in c.text for c in obj.rows[0].cells) if obj.rows else False:
            i+=1; continue
        ncols=len(obj.columns)
        if ncols==2:
            spec=r'>{\raggedright\arraybackslash}p{0.27\linewidth}>{\raggedright\arraybackslash}X'
        elif ncols==3:
            spec=r'>{\raggedright\arraybackslash}p{0.15\linewidth}>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}X'
        else:
            spec=r'>{\raggedright\arraybackslash}p{0.11\linewidth}' + r'>{\raggedright\arraybackslash}X'*(ncols-1)
        out.append(r'\begin{table}[H]')
        out.append(r'\centering\zihao{5}\renewcommand{\arraystretch}{1.22}')
        out.append(r'\begin{tabularx}{\linewidth}{'+spec+'}')
        out.append(r'\toprule')
        for ri,row in enumerate(obj.rows):
            cells=[cell_text(c) for c in row.cells]
            if ri==0:
                cells=[r'\textbf{'+c+r'}' for c in cells]
                out.append(' & '.join(cells)+r' \\ \midrule')
            else:
                out.append(' & '.join(cells)+r' \\')
        out.append(r'\bottomrule')
        out.append(r'\end{tabularx}')
        out.append(r'\end{table}')
        i+=1; continue

    p=obj
    # skip TOC styles and empty paragraphs
    style=(p.style.name or '').lower()
    if style.startswith('toc'):
        i+=1; continue
    rid=image_rid(p)
    if rid:
        # 标题或正文与图片同段时，先输出文字
        _text = p.text.strip()
        if _text:
            _lvl = heading_level(p)
            if _lvl == 1:
                if not first_h1:
                    out.append(r'\clearpage')
                first_h1=False
                out.append(r'\section{'+esc(_text)+'}')
            elif _lvl == 2:
                out.append(r'\subsection{'+esc(_text)+'}')
            elif _lvl == 3:
                out.append(r'\subsubsection{'+esc(_text)+'}')
            else:
                out.append(esc(_text))
        fig_no+=1
        fn=save_image(p,rid,fig_no)
        # caption is next non-empty paragraph starting with 图
        cap=''
        j=i+1
        while j<len(items):
            k2,o2=items[j]
            if k2!='p': break
            t=o2.text.strip()
            if not t: j+=1; continue
            if t.startswith('图'):
                cap=t
                i=j  # skip caption
            break
        cap=re.sub(r'^图\s*\d+[　\s]*','',cap).strip()
        out.append(r'\begin{figure}[H]')
        out.append(r'\centering')
        out.append(r'\includegraphics[width=0.94\linewidth,height=0.52\textheight,keepaspectratio]{media/'+fn+'}')
        if cap:
            out.append(r'\caption{'+esc(cap)+'}')
        out.append(r'\end{figure}')
        i+=1; continue

    text=p.text.strip()
    if not text:
        i+=1; continue
    lvl=heading_level(p)
    if lvl:
        title=esc(text)
        if lvl==1:
            if not first_h1:
                out.append(r'\clearpage')
            first_h1=False
            out.append(r'\section{'+title+'}')
        elif lvl==2:
            out.append(r'\subsection{'+title+'}')
        else:
            out.append(r'\subsubsection{'+title+'}')
        i+=1; continue

    # bullet groups
    if is_bullet(p):
        out.append(r'\begin{itemize}[leftmargin=2em,itemsep=2pt,topsep=2pt]')
        while i<len(items):
            k2,o2=items[i]
            if k2!='p' or not is_bullet(o2) or image_rid(o2): break
            t=o2.text.strip()
            if t:
                out.append(r'\item '+esc(t))
            i+=1
        out.append(r'\end{itemize}')
        continue

    out.append(esc(text))
    i+=1

body_tex='\n\n'.join(out)

# ---------- template ----------
preamble=r'''
\documentclass[12pt,a4paper]{ctexart}
\usepackage{fontspec}
\usepackage{xeCJK}
\usepackage[a4paper,top=2.5cm,bottom=2.5cm,left=2.6cm,right=2.6cm,headheight=15pt]{geometry}
\usepackage{graphicx}
\usepackage{float}
\usepackage{booktabs}
\usepackage{tabularx}
\usepackage{array}
\usepackage{longtable}
\usepackage{ragged2e}
\usepackage[table]{xcolor}
\usepackage{caption}
\usepackage{titlesec}
\usepackage{tocloft}
\usepackage{fancyhdr}
\usepackage{enumitem}
\usepackage{amssymb}
\usepackage{url}
\usepackage[hidelinks]{hyperref}
\usepackage{setspace}
\setlength{\emergencystretch}{3em}
\Urlmuskip=0mu plus 2mu\relax

\setCJKmainfont{SimSun}
\setCJKsansfont{SimHei}
\setCJKmonofont{FangSong}
\setmainfont{Times New Roman}

\definecolor{NankaiPurple}{HTML}{6D1B8F}
\definecolor{LightPurple}{HTML}{F3E9F7}

\setlength{\parindent}{2em}
\setlength{\parskip}{0.2em}
\linespread{1.5}
\setcounter{secnumdepth}{0}
\setcounter{tocdepth}{2}

\titleformat{\section}{\centering\heiti\zihao{3}\color{black}}{\thesection}{0pt}{}
\titlespacing*{\section}{0pt}{18pt plus 4pt minus 2pt}{10pt plus 2pt}
\titleformat{\subsection}{\heiti\zihao{4}\color{black}}{\thesubsection}{0pt}{}
\titlespacing*{\subsection}{0pt}{14pt plus 3pt minus 2pt}{6pt plus 1pt}
\titleformat{\subsubsection}{\heiti\zihao{-4}\color{black}}{\thesubsubsection}{0pt}{}
\titlespacing*{\subsubsection}{0pt}{10pt plus 2pt minus 1pt}{4pt}

\captionsetup{font={small},labelfont={bf},labelsep=quad,justification=centering}
\renewcommand{\figurename}{图}
\renewcommand{\tablename}{表}
\renewcommand{\arraystretch}{1.2}

\renewcommand{\contentsname}{目\quad 录}
\renewcommand{\cfttoctitlefont}{\hfill\heiti\zihao{3}}
\renewcommand{\cftaftertoctitle}{\hfill}
\renewcommand{\cftsecfont}{\songti\zihao{-4}}
\renewcommand{\cftsecpagefont}{\songti\zihao{-4}}
\renewcommand{\cftsubsecfont}{\songti\zihao{-4}}
\renewcommand{\cftsubsecpagefont}{\songti\zihao{-4}}
\setlength{\cftbeforesecskip}{3pt}
\setlength{\cftbeforesubsecskip}{1pt}

\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\zihao{5}\songti 南开空运 · 八里台}
\fancyhead[R]{\zihao{5}\songti 课程项目设计文档}
\fancyfoot[C]{\zihao{5}\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\zihao{5}\thepage}\renewcommand{\headrulewidth}{0pt}}

\begin{document}
'''

titlepage=r'''
\begin{titlepage}
\thispagestyle{empty}
\centering
\vspace*{0.8cm}
\includegraphics[width=3.0cm]{logo.png}\par
\vspace{1.2cm}
{\heiti\zihao{2} 课程项目设计文档}\par
\vspace{0.9cm}
{\color{NankaiPurple}\rule{0.78\linewidth}{1.2pt}}\par
\vspace{0.8cm}
{\heiti\zihao{1} 南开空运 · 八里台}\par
\vspace{0.35cm}
{\heiti\zihao{3} 校园无人机调度仿真}\par
\vspace{0.35cm}
{\songti\zihao{4} 低空经济 × 具身智能 × 校园配送}\par
\vspace{1.4cm}

{\zihao{-4}\renewcommand{\arraystretch}{1.55}
\begin{tabular}{r@{\quad}l}
课程名称：& C++程序设计基础\\
项目名称：& 南开空运 · 八里台\\
组\quad 号：& 24\\
小组成员：& 赵恺恒\quad 谢文博\quad 郭星宇\quad 廖尹宁\\
指导教师：& 王恺\quad 郭蕴\\
汇报日期：& 2026 年 12 月
\end{tabular}}\par

\vfill
{\color{NankaiPurple}\rule{0.78\linewidth}{0.6pt}}\par
\vspace{0.25cm}
{\songti\zihao{5} 南开大学 · 2026}
\end{titlepage}
'''

front=r'''
\pagenumbering{roman}
\tableofcontents
\clearpage
\pagenumbering{arabic}
'''

doc_tex=preamble+titlepage+front+body_tex+r'''
\end{document}
'''
doc_tex=doc_tex.replace(r'\textbackslash{}\{\}NankaiDrone',r'\textbackslash{}\allowbreak{}NankaiDrone')
doc_tex=doc_tex.replace(r'\section{八、参考文献与资料来源}',r'\section{八、参考文献与资料来源}'+'\n'+r'\sloppy')
open(os.path.join(OUT,'main.tex'),'w',encoding='utf-8').write(doc_tex)
print('written',os.path.join(OUT,'main.tex'),'figs',fig_no,'tables',table_no)
