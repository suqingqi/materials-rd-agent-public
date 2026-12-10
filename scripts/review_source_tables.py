"""Compare the existing Copilot export against author-table reference values transcribed
from publisher HTML on 2026-12-02. Not human-independent or PDF-page verification."""
import argparse,json
from pathlib import Path
from rd_agent.launch import read_copilot
A='https://www.jim.org.cn/EN/abstract/abstract14977.shtml'
B='https://www.mdpi.com/2073-4360/17/21/2933'
# Numeric facts and original categorical labels, Table 1 in A and Tables 1/5 in B.
R1=[(60,0,34.5,'NR'),(55,5,34.7,'NR'),(50,10,36.8,'NR'),(45,15,37.4,'V-1'),(40,20,37.8,'V-0'),(30,30,39.2,'NR'),(20,40,42.8,'V-0'),(15,45,41.6,'NR'),(10,50,39.8,'NR'),(0,60,34.0,'NR')]
R2=[('',100,0,0,17),('-10-00',90,10,0,19),('-00-10',90,0,10,20),('-10-10',80,10,10,20),('-15-15',70,15,15,23),('-20-20',60,20,20,24)]
CONE={'EVA1':(167.95,417.74),'EVA5':(253,928.12),'EVA7':(399.91,1895.28),'EVA10':(498.11,2586.84)}
def review(path):
    rows={r.sample_id:r for r in read_copilot(path) if r.origin.value=='literature_reported'}; checks=[]
    def compare(name,field,expected,source,table):
        r=rows[name];actual=r.components[field] if field in r.components else next(p.value for p in r.properties if p.name==field)
        checks.append(dict(sample=name,field=field,expected=expected,actual=actual,match=actual==expected,source=source,table=table))
    for i,(ath,adp,loi,ul) in enumerate(R1,1):
        for k,v in [('EVA',40),('ATH',ath),('ADP',adp),('loi',loi),('burning_rating',ul)]:compare('EVA'+str(i),k,v,A,'Table 1')
    for suffix,blend,app,st,loi in R2:
        for k,v in [('ldpe_eva_blend_reported',blend),('app_reported',app),('stvtz_reported',st),('loi',loi),('burning_rating','HB')]:compare('LDPE/EVA'+suffix,k,v,B,'Table 1' if k not in ('loi','burning_rating') else 'Table 5')
    for n,(p,t) in CONE.items():
        compare(n,'phrr',p,A,'Table 2');compare(n,'tsr',t,A,'Table 2')
    return {'review_date':'2026-12-02','review_type':'developer-assisted publisher HTML table reconciliation; not independent human review','records':len(rows),'matched':sum(r['match'] for r in checks),'fields_checked':len(checks),'checks':checks,'limitations':['No PDF physical page/hash verification','No independent second reviewer','No verification of missing thickness, transparency, or all test metadata','No HUMAN_VERIFIED status changes']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--copilot',required=True);p.add_argument('--output',required=True);a=p.parse_args();r=review(a.copilot);Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['matched'],r['fields_checked']);raise SystemExit(int(r['matched']!=r['fields_checked']))
