"""Build five portable aggregate views. Desktop opening remains a manual release check."""
import json, csv, io, zipfile, uuid, xml.etree.ElementTree as ET
from xml.sax.saxutils import escape


def pack(dest,entries):
    with zipfile.ZipFile(dest,'w') as z:
        for name,value in entries.items():
            info=zipfile.ZipInfo(name)
            info.create_system=3
            z.writestr(info,value,compress_type=zipfile.ZIP_STORED)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if name.endswith('.twb'):ET.fromstring(z.read(name))
            elif not name.endswith('.csv'):json.loads(z.read(name))


def build(folder,d):
    views=[
      ('CT gap vs US in USD',[(str(r['year']),r['standard_gap']) for r in d['adjusted'] if r['area']=='CT']),
      ('CT service gaps in USD',[(r['service'],r['gap_usd']) for r in d['service_gaps'] if r['year']==2024 and r['area']=='CT']),
      ('New England ER visits per 1000',[(r['area'],r['er_1k']) for r in d['new_england'] if r['year']==2024]),
      ('Rated hospitals by volume in percent',[(r['cohort'],r['facility_pct']) for r in d['exposure'] if r['segment']=='volume_band']),
      ('Rating linkage in hospitals',[(r['outcome'],r['facilities']) for r in d['linkage']])]
    entries={}
    sources=[]
    sheets=[]
    tables=[]
    sections=[]
    for i,(title,rows) in enumerate(views):
        key='View'+str(i+1)
        assert len(rows)==len(set(x[0] for x in rows)) and all(x[1] is not None for x in rows)
        buf=io.StringIO()
        csv.writer(buf,lineterminator='\n').writerows([['Category','Metric'],*rows])
        entries['Data/'+key+'.csv']=buf.getvalue()
        columns="""<column datatype='string' name='[Category]' role='dimension' type='nominal'/>
        <column datatype='real' name='[Metric]' role='measure' type='quantitative'/>"""
        sources.append(f"""<datasource caption='{title}' inline='true' name='{key}' version='18.1'>
        <connection class='textscan' directory='Data' filename='{key}.csv' separator=',' header='yes' charset='UTF-8'>
        <relation name='{key}' table='[{key}#csv]' type='table'><columns header='yes' separator=','>
        <column datatype='string' name='Category' ordinal='0'/><column datatype='real' name='Metric' ordinal='1'/>
        </columns></relation></connection>{columns}</datasource>""")
        sheets.append(f"""<worksheet name='{title}'><table><view><datasources><datasource caption='{title}' name='{key}'/></datasources>
        <datasource-dependencies datasource='{key}'>{columns}
        <column-instance column='[Category]' derivation='None' name='[none:Category:nk]' pivot='key' type='nominal'/>
        <column-instance column='[Metric]' derivation='Sum' name='[sum:Metric:qk]' pivot='key' type='quantitative'/>
        </datasource-dependencies><aggregation value='true'/></view><style/><panes><pane><view><breakdown value='auto'/></view><mark class='Bar'/></pane></panes>
        <rows>[{key}].[none:Category:nk]</rows><cols>[{key}].[sum:Metric:qk]</cols></table></worksheet>""")
        m='#table(type table [Category=text, Metric=number], {'+','.join('{'+json.dumps(a,ensure_ascii=False)+','+str(b)+'}' for a,b in rows)+'})'
        tables.append(dict(name=key,columns=[dict(name=k,dataType=t,sourceColumn=k,summarizeBy='none') for k,t in [('Category','string'),('Metric','double')]],partitions=[dict(name=key,mode='import',source=dict(type='m',expression=m))]))
        refs=[key+'.Category',key+'.Metric']
        selects=[{'Column':{'Expression':{'SourceRef':{'Source':'v'}},'Property':k},'Name':ref} for k,ref in zip(['Category','Metric'],refs)]
        visual=dict(visualType='tableEx',projections={'Values':[dict(queryRef=x) for x in refs]},prototypeQuery={'Version':2,'From':[dict(Name='v',Entity=key,Type=0)],'Select':selects},drillFilterOtherVisuals=True)
        pos=dict(x=40,y=34,z=0,width=800,height=620,tabOrder=0)
        conf=dict(name=f'{i+1:020x}',layouts=[dict(id=0,position=pos)],singleVisual=visual)
        sections.append(dict(name='ReportSection'+str(i),displayName=title,ordinal=i,filters='[]',width=900,height=700,displayOption=1,visualContainers=[dict(**pos,config=json.dumps(conf),filters='[]')]))
    entries['Medicare.twb']="""<?xml version="1.0" encoding="utf-8"?>
<workbook original-version="18.1" source-build="2022.4.0 (20224.22.1202.2325)" source-platform="win" version="18.1"><preferences/><datasources>"""+''.join(sources)+'</datasources><worksheets>'+''.join(sheets)+'</worksheets></workbook>'
    pack(folder/'Medicare.twbx',entries)
    power={'Medicare.pbip':dict(version='1.0',artifacts=[dict(report=dict(path='Medicare.Report'))],settings=dict(enableAutoRecovery=True)),
    'Medicare.Report/definition.pbir':dict(version='1.0',datasetReference=dict(byPath=dict(path='../Medicare.SemanticModel'))),
    'Medicare.Report/report.json':dict(config=json.dumps(dict(version='5.55',activeSectionIndex=0)),filters='[]',sections=sections,resourcePackages=[],layoutOptimization=0),
    'Medicare.SemanticModel/definition.pbism':dict(version='1.0',settings={}),
    'Medicare.SemanticModel/model.bim':dict(name='Medicare',compatibilityLevel=1550,model=dict(culture='en-US',tables=tables))}
    pack(folder/'Medicare-PowerBI.zip',{k:json.dumps(v,indent=2) for k,v in power.items()})
