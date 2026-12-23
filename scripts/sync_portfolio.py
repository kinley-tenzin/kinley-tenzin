"""Import only the portfolio's publicly displayed records into README.md.
Run locally; never commit your portfolio's .env or ZIP. Standard library only.
"""
import argparse, json, re, urllib.request, urllib.parse, zipfile, html
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS={
 'profile':'name,title,hero_intro,about,location,linkedin_url,github_url',
 'projects':'title,category,short_description,my_role,tools,outcome,github_url,demo_url,featured',
 'skills':'name,category,level',
 'experience':'title,organization,location,start_date,end_date,description,skills_used',
 'education':'degree,institution,location,major,start_year,end_year,description,relevant_subjects',
 'achievements':'title,organization,date,description,external_url',
 'certificates':'title,issuer,issue_date,description,external_url',
 'site_settings':'sections_enabled',
}
def load_env(path):
 if path.suffix.lower()=='.zip':
  with zipfile.ZipFile(path) as z:
   matches=[n for n in z.namelist() if n.endswith('/.env') or n=='.env']
   if len(matches)!=1: raise ValueError('ZIP must contain exactly one .env')
   raw=z.read(matches[0]).decode('utf-8-sig')
 else: raw=(path/'.env' if path.is_dir() else path).read_text(encoding='utf-8-sig')
 return {k.strip():v.strip().strip('"\'') for line in raw.splitlines() if line.strip() and not line.lstrip().startswith('#') and '=' in line for k,v in [line.split('=',1)]}
def fetch(path,include_email=False):
 env=load_env(path); base=env.get('VITE_SUPABASE_URL','').rstrip('/').removesuffix('/rest/v1'); key=env.get('VITE_SUPABASE_ANON_KEY','')
 parsed=urllib.parse.urlparse(base)
 if parsed.scheme!='https' or not parsed.hostname or not key: raise ValueError('Missing HTTPS Supabase URL or public browser key')
 result={}
 for table,fields in FIELDS.items():
  params={'select':fields+(',email' if include_email and table=='profile' else '')}
  if table not in ('profile','site_settings'): params.update(visible='eq.true',order='sort_order')
  url=base+'/rest/v1/'+table+'?'+urllib.parse.urlencode(params)
  req=urllib.request.Request(url,headers={'apikey':key,'Authorization':'Bearer '+key,'Accept':'application/json'})
  try:
   with urllib.request.urlopen(req,timeout=15) as response: result[table]=json.load(response)
  except Exception as exc: raise RuntimeError(f'Unable to read public {table} records ({type(exc).__name__}). README unchanged.') from None
 if not result['profile']: raise ValueError('No public profile returned. README unchanged.')
 return result

def md(v):
 return re.sub(r'([\\`*_{}\[\]()#!|])',r'\\\1',html.escape(str(v or ''),quote=False)).replace('\r',' ').replace('\n',' ').strip()
def items(v): return ', '.join(md(x) for x in (v if isinstance(v,list) else [v]) if x)
def link(url,label):
 url=str(url or ''); parsed=urllib.parse.urlparse(url)
 if parsed.scheme not in ('http','https') or not parsed.hostname or any(c in url for c in '<>\r\n '): return ''
 return f'[{label}](<{url}>)'
def render(d,include_email=False):
 p=d['profile'][0]; settings=(d.get('site_settings') or [{}])[0]; enabled=settings.get('sections_enabled') or {}; out=['## Portfolio details','',f'**{md(p.get("name"))}** — {md(p.get("title"))}','']
 for k in ('hero_intro','about','location'):
  if p.get(k): out.extend([md(p[k]),''])
 for k,label in [('linkedin_url','LinkedIn'),('github_url','GitHub')]:
  l=link(p.get(k),label)
  if l: out.append(l+'  ')
 if include_email and p.get('email'): out.append('Email: '+md(p['email']))
 out.append('')
 if d.get('skills') and enabled.get('skills',True):
  out+=['### Skills','']
  groups={}
  for s in d['skills']: groups.setdefault(s.get('category') or 'Other',[]).append(md(s.get('name'))+(f' ({md(s["level"])})' if s.get('level') else ''))
  for category,skills in groups.items(): out.append(f'- **{md(category)}:** '+', '.join(skills))
  out.append('')
 for table,title,primary,secondary in [('projects','Portfolio projects','title','category'),('experience','Experience','title','organization'),('education','Education','degree','institution'),('achievements','Achievements','title','organization'),('certificates','Certifications','title','issuer')]:
  if not d.get(table) or not enabled.get(table,True): continue
  out+=['### '+title,'']
  for row in d[table]:
   head='**'+md(row.get(primary))+'**'; sub=md(row.get(secondary)); out.append('- '+head+(' — '+sub if sub else ''))
   dates=' – '.join(md(row[k]) for k in ('start_date','end_date','start_year','end_year') if row.get(k)) or md(row.get('issue_date') or row.get('date'))
   if dates: out.append('  - '+dates)
   for key,label in [('location','Location'),('major','Major'),('short_description','Overview'),('description','Details'),('my_role','Role'),('outcome','Outcome')]:
    if row.get(key): out.append(f'  - {label}: {md(row[key])}')
   for key,label in [('tools','Tools'),('skills_used','Skills'),('relevant_subjects','Subjects')]:
    if row.get(key): out.append(f'  - {label}: {items(row[key])}')
   links=[link(row.get(k),l) for k,l in [('github_url','Source'),('demo_url','Demo'),('external_url','More information')]]
   if any(links): out.append('  - '+' · '.join(x for x in links if x))
  out.append('')
 return '\n'.join(out).strip()
def main():
 parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('portfolio',type=Path,help='Portfolio.zip, portfolio directory or .env path'); parser.add_argument('--include-email',action='store_true',help='Publish the portfolio email too'); args=parser.parse_args()
 try:
  data=fetch(args.portfolio,args.include_email); section=render(data,args.include_email); path=ROOT/'README.md'; old=path.read_text(encoding='utf-8'); start='<!-- PORTFOLIO_SYNC_START -->'; end='<!-- PORTFOLIO_SYNC_END -->'; pattern=re.escape(start)+r'.*?'+re.escape(end)
  new,n=re.subn(pattern,lambda _:start+'\n\n'+section+'\n\n'+end,old,flags=re.S)
  if n!=1: raise ValueError('README sync markers missing or duplicated; no changes made')
  path.write_text(new,encoding='utf-8'); print('Updated README.md with public portfolio details. Review the changes before committing.')
 except Exception as exc: parser.exit(1,str(exc)+'\n')
if __name__=='__main__': main()
