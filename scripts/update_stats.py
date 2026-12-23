"""Regenerate profile SVGs using the GitHub REST and GraphQL APIs."""
import os, json, urllib.request, datetime
from pathlib import Path
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parents[1]
USER = os.environ.get('PROFILE_USER', 'kinley-tenzin')
TOKEN = os.environ.get('GITHUB_TOKEN', '')
HEADERS = {'Accept':'application/vnd.github+json','User-Agent':'profile-readme-generator'}
if TOKEN: HEADERS['Authorization'] = 'Bearer ' + TOKEN

def request(url, data=None):
    headers = dict(HEADERS)
    if data is not None: headers['Content-Type']='application/json'
    req = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

def text(x,y,s,c='#e6edf3',size=16,bold=False):
    return f'<text x="{x}" y="{y}" fill="{c}" font-family="monospace" font-size="{size}" font-weight="{"bold" if bold else "normal"}">{escape(str(s))}</text>'

def panel(height, content):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="{height}" viewBox="0 0 900 {height}"><rect x="1" y="1" width="898" height="{height-2}" rx="13" fill="#0d1117" stroke="#30363d"/><path d="M20 2 H880" stroke="#79c0ff" stroke-width="2"/>{content}</svg>'

def write(name, data):
    (ROOT/'stats'/name).write_text(data,encoding='utf-8')

def dashboard(user, date):
    c=text(24,30,'PUBLIC GITHUB STATISTICS','#79c0ff',16,True)
    for i,(key,label) in enumerate([('public_repos','Public repositories'),('followers','Followers'),('following','Following')]):
        x=24+i*286
        c+=f'<rect x="{x}" y="44" width="280" height="70" rx="8" fill="#161b22" stroke="#30363d"/>'
        c+=text(x+15,76,user[key],'#7ee787',25,True)+text(x+15,99,label,'#8b949e',13)
    c+=text(24,139,'Updated: '+date+' UTC | GitHub API','#8b949e',12)
    return panel(155,c)

def activity(calendar, date):
    c=text(24,30,'CONTRIBUTION ACTIVITY','#79c0ff',17,True)
    c+=text(24,53,str(calendar['totalContributions'])+' contributions in the returned calendar','#8b949e',14)
    weeks=calendar['weeks']; max_count=max((d['contributionCount'] for w in weeks for d in w['contributionDays']),default=0)
    colors=['#161b22','#0e4429','#006d32','#26a641','#39d353']
    last_month=None
    for i,w in enumerate(weeks):
        x=24+i*16
        for d in w['contributionDays']:
            day=datetime.date.fromisoformat(d['date']); row=(day.weekday()+1)%7; n=d['contributionCount']
            level=0 if n==0 else min(4, max(1, (4*n+max_count-1)//max(1,max_count)))
            c+=f'<rect x="{x}" y="{85+row*16}" width="12" height="12" rx="2" fill="{colors[level]}"><title>{escape(d["date"])}: {n} contributions</title></rect>'
        if w['contributionDays']:
            first=datetime.date.fromisoformat(w['contributionDays'][0]['date'])
            month=first.strftime('%b')
            if month!=last_month:
                if i<52: c+=text(x,76,month,'#8b949e',10)
                last_month=month
    c+=text(24,218,'Updated: '+date+' UTC | GitHub contribution calendar','#8b949e',12)
    return panel(235,c)

def main():
    date=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    user=request('https://api.github.com/users/'+USER)
    write('dashboard.svg',dashboard(user,date))
    try:
        if not TOKEN: raise RuntimeError('GitHub token not provided')
        query='''query($login:String!) { user(login:$login) { contributionsCollection { contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }'''
        result=request('https://api.github.com/graphql',{'query':query,'variables':{'login':USER}})
        if result.get('errors'): raise RuntimeError('GraphQL calendar unavailable')
        cal=result['data']['user']['contributionsCollection']['contributionCalendar']
        write('activity.svg',activity(cal,date))
    except Exception as exc:
        print('Contribution chart not updated; preserving existing asset:',type(exc).__name__)
        # Stats can still be updated even when the calendar API is unavailable.

if __name__=='__main__': main()
