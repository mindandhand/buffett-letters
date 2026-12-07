#!/usr/bin/env python3
"""Build the editorial university-reading guide separately from full translations."""
import json
from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from build_word import build
ROOT=Path(__file__).resolve().parents[1]

def main():
 folder=ROOT/'大学演讲';source=folder/'README.md';out=folder/'大学演讲目录与导读.docx'
 build(source);source.with_suffix('.docx').replace(out)
 meta=json.loads((folder/'来源清单.json').read_text())
 records=meta['campus_entries']+meta['student_visits']+meta['unverified_leads']
 links={s['label']:s['url'] for r in records for s in r['sources']}
 links.update({'下载目录与导读Word':out.name,'来源清单':'来源清单.json','项目首页':'../README.md','翻译审核记录':'../校对记录/大学演讲翻译审核.json'})
 doc=Document(out)
 for p in doc.paragraphs:
  labels=p.text.split(' · ')
  if not labels or not all(label in links for label in labels):continue
  for child in list(p._p):
   if child.tag!=qn('w:pPr'):p._p.remove(child)
  for i,label in enumerate(labels):
   if i:p.add_run(' · ')
   h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(links[label],RT.HYPERLINK,is_external=True))
   run=OxmlElement('w:r');pr=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'0563C1');pr.append(color);run.append(pr)
   text=OxmlElement('w:t');text.text=label;run.append(text);h.append(run);p._p.append(h)
 doc.core_properties.title='巴菲特大学演讲目录与导读';doc.save(out)
 print(str(out.relative_to(ROOT)))

if __name__=='__main__':main()
