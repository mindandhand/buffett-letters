#!/usr/bin/env python3
"""Download known Buffett campus sources with the system curl; no Python packages needed."""
import argparse,hashlib,html,json,os,plistlib,shutil,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[1]

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 parser=argparse.ArgumentParser(description='下载4份英文PDF、可用报道网页，并保存全部9组来源入口。视频只保存链接。')
 parser.add_argument('--output',type=Path,default=Path.home()/'Downloads/巴菲特大学演讲',help='下载目录，默认 ~/Downloads/巴菲特大学演讲')
 network=parser.add_mutually_exclusive_group()
 network.add_argument('--no-proxy',action='store_true',help='忽略环境变量中的代理，尝试直连')
 network.add_argument('--proxy',help='可选代理，例如 http://127.0.0.1:7890 或 socks5h://127.0.0.1:7890')
 parser.add_argument('--dry-run',action='store_true',help='只列出计划，不写文件或联网')
 args=parser.parse_args()
 meta=json.loads((ROOT/'大学演讲/来源清单.json').read_text())
 records=[r for r in meta['campus_entries'] if r['id']!='1984-columbia']
 jobs=[];portals=[]
 for r in records:
  links=[]
  for i,s in enumerate(r['sources'],1):
   url=s['url']
   if urlparse(url).scheme not in ('https','http'):continue  # local reading editions are not remote sources
   host=urlparse(url).hostname or ''
   if host in ('www.youtube.com','youtube.com','youtu.be'):
    name=f"{r['id']}-{i}-video.webloc";kind='video_link'
   elif 'verified_pdf' in r and urlparse(url).path.lower().endswith('.pdf'):
    name=r['verified_pdf']['name'];kind='pdf'
   else:name=f"{r['id']}-{i}.html";kind='webpage'
   job={'id':r['id'],'school':r['school'],'label':s['label'],'url':url,'file':name,'kind':kind}
   if kind=='pdf':job['reviewed_sha256']=r['verified_pdf']['sha256']
   jobs.append(job);links.append(job)
  portals.append((r,links))
 if args.dry_run:
  print(f'共{len(records)}组；{sum(j["kind"]=="pdf" for j in jobs)}份PDF；视频仅保存入口。输出：{args.output}')
  for j in jobs:print(f'{j["kind"]}: {j["file"]}\n  {j["url"]}')
  return
 if not shutil.which('curl'):parser.error('未找到curl；macOS通常自带此命令。')
 args.output=args.output.expanduser().resolve();args.output.mkdir(parents=True,exist_ok=True)
 def fetch(job):
  j=dict(job);target=args.output/j['file'];temp=None
  try:
   if j['kind']=='video_link':
    target.write_bytes(plistlib.dumps({'URL':j['url']}));j['status']='link_saved';return j
   if target.exists() and j['kind']=='pdf' and digest(target)==j.get('reviewed_sha256'):
    j.update(status='existing_verified',sha256=digest(target),bytes=target.stat().st_size);return j
   fd,tmp=tempfile.mkstemp(prefix='.buffett-download-',dir=args.output);os.close(fd);temp=Path(tmp)
   cmd=['curl','--fail','--location','--silent','--show-error','--retry','2','--retry-delay','1','--connect-timeout','15','--max-time','60','--proto','=https','--proto-redir','=https','--user-agent','Buffett-University-Reading-Project/1.0']
   if args.no_proxy:cmd.extend(['--noproxy','*'])
   elif args.proxy:cmd.extend(['--proxy',args.proxy])
   cmd.extend(['--output',str(temp),j['url']])
   proc=subprocess.run(cmd,capture_output=True,text=True)
   if proc.returncode:raise RuntimeError(proc.stderr.strip()[-600:] or f'curl exit {proc.returncode}')
   payload=temp.read_bytes()
   if j['kind']=='pdf' and not payload.startswith(b'%PDF-'):raise RuntimeError('服务器返回的不是PDF，可能是拦截页面。')
   if not payload:raise RuntimeError('服务器返回空文件。')
   current=digest(temp);j.update(sha256=current,bytes=len(payload))
   if j['kind']=='pdf' and current!=j.get('reviewed_sha256'):
    target=target.with_name(target.stem+'-source-changed'+target.suffix);j['file']=target.name;j['warning']='来源文件与已核验版本不同，另存保留，需复核。'
   if target.exists() and digest(target)!=current:
    target=target.with_name(target.stem+'-'+current[:8]+target.suffix);j['file']=target.name
   temp.replace(target);temp=None
   j['status']='downloaded_pdf' if j['kind']=='pdf' else 'downloaded_webpage_unverified'
   if j['kind']=='webpage':j['warning']='网页可能含导航、脚本或访问提示；请在浏览器打开确认，不等同于完整实录。'
  except Exception as e:j.update(status='failed',error=str(e))
  finally:
   if temp is not None:temp.unlink(missing_ok=True)
  return j
 with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(fetch,jobs))
 report={'downloaded_at':datetime.now(timezone.utc).isoformat(),'groups':len(records),'note':'4份PDF加其他网页/视频入口，不是9份完整文字稿；未生成翻译。视频未下载。','files':results}
 (args.output/'下载清单.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 byurl={j['url']:j for j in results};parts=['<!doctype html><meta charset="utf-8"><title>巴菲特大学演讲下载入口</title><style>body{font:17px/1.7 system-ui;max-width:950px;margin:35px auto;padding:0 20px}li{margin:12px 0}small{color:#555}</style><h1>巴菲特大学演讲下载入口</h1><p>9组资料含4份PDF，其他为报道、节选与视频。视频仅保存入口，不能视为完整文字稿。</p>']
 for r,links in portals:
  parts.extend([f'<h2>{html.escape(r["date"]+" "+r["school"])}</h2>',f'<p>{html.escape(r["note"])}</p><ul>'])
  for link in links:
   j=byurl[link['url']];label=html.escape(j['label']);url=html.escape(j['url'],quote=True)
   local='' if j['status']=='failed' else f' · <a href="{html.escape(j["file"],quote=True)}">本地文件或视频入口</a>'
   parts.append(f'<li><a href="{url}">{label} 原始网站</a>{local}<br><small>{html.escape(j["status"])} {html.escape(j.get("error",j.get("warning","")))}</small></li>')
  parts.append('</ul>')
 (args.output/'打开下载入口.html').write_text('\n'.join(parts))
 for j in results:print(f'{j["status"]}: {j["file"]}'+(f' — {j["error"]}' if j['status']=='failed' else ''))
 failed=sum(j['status']=='failed' for j in results)
 print(f'\n目录：{args.output}\n打开“打开下载入口.html”可查看全部9组原始链接。失败{failed}项，可配置代理后重跑。')
 if failed:raise SystemExit(1)

if __name__=='__main__':main()
