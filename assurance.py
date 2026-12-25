"""Independent source checks and analytical outputs for the pinned release."""
from collections import Counter
from math import isclose
from acquire import SOURCE, read, ROOT
from analytics import group, pct, dollars, number, FIELDS, SERVICES
import hashlib,json


def fingerprint():
    return hashlib.sha256(json.dumps({k:v['fields'] for k,v in SOURCE.items()},sort_keys=True).encode()).hexdigest()


def reason(x):
    if x in ('*','','Not Available','Not Applicable'):
        return {'*':'Suppressed','':'Missing','Not Available':'Unavailable','Not Applicable':'Not applicable'}[x]
    try:
        number(x)
        return 'Available'
    except ValueError:
        return 'Invalid'


def weight(rows):
    rated=[r for r in rows if r['stars'] is not None]
    def total(k,rs):
        return sum(r[k] for r in rs)
    ds=total('discharges',rows)
    paid=total('medicare',rows)
    rd=total('discharges',rated)
    rp=total('medicare',rated)
    return dict(facilities=len(rows),rated=len(rated),facility_pct=pct(len(rated),len(rows)),
                discharges=ds,rated_discharges=rd,volume_pct=pct(rd,ds),medicare=paid,rated_usd=rp,
                payment_pct=pct(rp,paid),all_per_discharge=dollars(paid,ds),
                rated_per_discharge=dollars(rp,rd) if rd else None)


def extend(d):
    raw=read()
    h=d['hospitals']
    d['exposure']=[dict(segment='National',cohort='All IPPS',**weight(h))]
    for r in h:
        r['volume_band']=['0–499','500–1499','1500–2999','3000+'][sum(r['discharges']>=i for i in (500,1500,3000))]
    for k in ('state','volume_band','ownership','emergency','kind'):
        for label,rs in group(h,k).items():
            d['exposure'].append(dict(segment=k,cohort=label,**weight(rs)))
    idx={(r['year'],r['area'],r['age']):r for r in d['panel']}
    d['adjusted']=[]
    d['peers']=[]
    for r in d['bi']:
        a,y=r['area'],r['year']
        if a=='US':continue
        u=idx[y,'US','All']
        mixed=sum(idx[y,a,k]['standard_pc']*idx[y,'US',k]['original'] for k in ['<65','>=65'])/u['original']
        d['adjusted'].append(dict(year=y,area=a,actual_gap=round(r['paid_pc']-u['paid_pc'],2),
            standard_gap=round(r['standard_pc']-u['standard_pc'],2),adjusted_pc=round(mixed,2),adjusted_gap=round(mixed-u['standard_pc'],2)))
        if a=='CT':
            def distance(t):
                return abs(t['ma_pct']-r['ma_pct'])+abs(t['dual_pct']-r['dual_pct'])
            pool=[t for t in d['bi'] if t['year']==y and t['area'] not in ('US','CT')]
            for t in sorted(pool,key=lambda t:(distance(t),t['area']))[:5]:
                d['peers'].append(dict(year=y,peer=t['area'],distance_pp=round(distance(t),3),
                    ma_pct=t['ma_pct'],dual_pct=t['dual_pct'],ct_gap=round(r['standard_pc']-t['standard_pc'],2)))
    d['bridge']=[]
    for x in d['adjusted']:
        gaps=[r['gap_usd'] for r in d['service_gaps'] if (r['area'],r['year'])==(x['area'],x['year'])]
        if not gaps:continue
        complete=len(gaps)==17 and None not in gaps
        d['bridge'].append(dict(year=x['year'],area=x['area'],published_gap=x['standard_gap'],
            selected_sum=round(sum(gaps),2) if complete else None,
            unallocated=round(x['standard_gap']-sum(gaps),2) if complete else None))
    for row in d['sensitivity']:
        selected=[x for x in d['counties'] if x['year']==2024 and x['state']==row['state'] and x['status']=='Published' and (x['original'] or 0)>=row['floor']]
        row['population_pct']=pct(sum(x['original'] or 0 for x in selected),idx[2024,row['state'],'All']['original'])
    d['missingness']=[]
    for row in raw['geo']['rows']:
        missing=[k for k,x in zip(SOURCE['geo']['fields'][5:],row[5:]) if reason(x)=='Suppressed']
        if missing:
            d['missingness'].append(dict(year=int(row[0]),area=row[2],code=row[3],age=row[4],reason='Suppressed',fields=' | '.join(missing)))
    q={r[0]:r for r in raw['quality']['rows']}
    d['rating_review']=[dict(ccn=r['ccn'],state=r['state'],link=r['link'],
        reason=reason(q[r['ccn']][5]) if r['link']=='Matched' else r['link'],
        directory_state=q[r['ccn']][1] if r['ccn'] in q else None) for r in h if r['stars'] is None]
    d['catalog']=[dict(metric=k,source=src,grain=grain,owner=owner,unit=unit,rule=rule,report=target)
      for k,src,grain,owner,unit,rule,target in [
      ('standard_pc','geo','Residence year age','Finance','USD','Published standardized total / Original count','panel'),
      ('paid_pc','geo','Residence year age','Finance','USD','Published actual total / Original count','panel'),
      ('adjusted_gap','geo','State year','Analytics','USD','National age weights minus published US benchmark','adjusted'),
      ('readmit_pct','geo','Residence year age','Quality','Percent','Published rate times 100','panel'),
      ('er_1k','geo','Residence year age','Analytics','Visits per 1000','Retain published rate','panel'),
      ('volume_pct','inpatient and quality','Hospital cohort','Steward','Percent','Rated discharges / discharges','exposure'),
      ('payment_pct','inpatient and quality','Hospital cohort','Steward','Percent','Rated dollars / Medicare dollars','exposure'),
      ('ccn','inpatient and quality','Facility','Steward','Text','Six characters and same state','rating_review')]]
    d['actions']=[dict(**x,priority='Review' if x['status']=='Review' else 'Monitor',
        evidence=f,closure_test=t,review_by='Before each release') for x,f,t in zip(d['incidents'],
        ['boundaries','rating_review','exposure','missingness'],
        ['No shared geography trend across break','Recheck CCN and state against approved directory','Preserve denominator and unrated group','No values inferred for suppressed cells'],strict=True)]
    ip=raw['inpatient']['rows']
    src={r[0]:r for r in ip}
    geo={(int(r[0]),'US' if r[1]=='National' else r[2],r[4]):r for r in raw['geo']['rows'] if r[1]!='County'}
    tests={
      'Source field order':fingerprint()=='3eb619bade6e1ad93ae691cc04f407c8a4e498eeb24336a39d22211bbb58d8a9',
      'Projection widths':all(len(r)==len(SOURCE[k]['fields']) for k,v in raw.items() for r in v['rows']),
      'Geography numeric domain':all(reason(x) in ('Available','Suppressed') for r in raw['geo']['rows'] for x in r[5:]),
      'Provider key equality':set(src)=={r['ccn'] for r in h},
      'Directory uniqueness':len(q)==len(raw['quality']['rows']),
      'Provider row count':len(ip)==len(h)==3044,
      'Dollars to source':all(int(src[r['ccn']][6])==r['medicare'] for r in h),
      'Discharges to source':all(int(src[r['ccn']][7])==r['discharges'] for r in h),
      'State agreement':all(r['link']!='Matched' or q[r['ccn']][1]==r['state'] for r in h),
      'No rating on failed join':all(r['stars'] is None or r['link']=='Matched' for r in h),
      'Panel source values':all(number(geo[key][15])==r['standard_pc'] for key,r in idx.items()),
      'Age denominator':all(sum(idx[r['year'],r['area'],a]['original'] for a in ('<65','>=65'))==r['original'] for r in d['bi']),
      'Calendar completeness':len(idx)==1716,
      'Unrated baseline':len(d['rating_review'])==400,
      'Coverage bounds':all(0<=r[k]<=100 for r in d['exposure'] for k in ['volume_pct','facility_pct','payment_pct']),
      'Suppression trace':sum(len(r['fields'].split(' | ')) for r in d['missingness'])==8755,
      'No silent service inference':all(r['selected_sum'] is not None or r['unallocated'] is None for r in d['bridge']),
      'CT regression':next(r for r in d['adjusted'] if r['area']=='CT' and r['year']==2024)['adjusted_gap']==446.22}
    d['checks'].extend(dict(control=k,exceptions=int(not ok),owner='Release analyst',status='Pass' if ok else 'Block') for k,ok in tests.items())
    failures=[x['control'] for x in d['checks'] if x['status']!='Pass']
    if failures:raise ValueError(failures)


def reconcile(db,d):
    db.executescript((ROOT/'sql/atlas.sql').read_text())
    result=db.execute('select * from portfolio order by year,area')
    d['portfolio']=[dict(zip([c[0] for c in result.description],r)) for r in result]
    mix={(y,a):v for y,a,v in db.execute('select * from mix')}
    bridge={(y,a):(x,v,i) for y,a,x,v,i in db.execute('select * from financial_bridge')}
    for r in d['decomposition']:
        assert all(abs(a-r[k])<.011 for a,k in zip(bridge[r['year'],r['area']],('change_usd','volume_usd','per_person_usd')))
    for p,r in zip(d['portfolio'],sorted(d['adjusted'],key=lambda x:(x['year'],x['area'])),strict=True):
        assert (p['area'],p['year'],p['gap'])==(r['area'],r['year'],r['standard_gap'])
        assert abs(mix[p['year'],p['area']]-r['adjusted_pc'])<.0051
    assert set(x[0] for x in db.execute('select * from incomplete'))=={r['ccn'] for r in d['rating_review']}
    assert sorted(db.execute('select * from coverage_audit'))==sorted((r['cohort'],r['facilities'],r['rated'],r['rated_discharges'],r['discharges'],r['medicare']) for r in d['exposure'] if r['segment']=='state')
