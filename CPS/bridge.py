"""RadioFoundry-specific qdmr interchange for conventional channels."""
import json,re
from decimal import Decimal
MODES=('Analog FM','DMR','P25','NXDN')

def check(row):
    mode=row['Mode']
    if mode not in MODES:raise ValueError('Choose FM, DMR, P25 or NXDN')
    if not row.get('Name','').strip() or len(row['Name'])>16:raise ValueError('Use a channel name of 1–16 characters')
    for f in ('RX Frequency','TX Frequency'):
        if not re.fullmatch(r'\d{1,3}(?:\.\d{1,6})?',row[f]) or not 0<Decimal(row[f])<1000:raise ValueError('Check '+f+' in MHz')
    if mode=='P25' and (not re.fullmatch('[0-9A-Fa-f]{1,3}',row.get('NAC') or '293') or int(row.get('NAC') or '293',16)>=0xf7e and int(row.get('NAC') or '293',16)<=0xf7f):raise ValueError('Enter a conventional NAC in hexadecimal')
    if mode=='NXDN' and not 0<=int(row.get('RAN') or 1)<=63:raise ValueError('RAN must be 0–63')
    if mode=='DMR' and (not 0<=int(row.get('Color Code') or 1)<=15 or int(row.get('Time Slot') or 1) not in (1,2)):raise ValueError('Check color code and time slot')
    if mode!='Analog FM' and row.get('Talkgroup') and not 1<=int(row['Talkgroup'])<=(65535 if mode in ('P25','NXDN') else 16777214):raise ValueError('Invalid group number')

def yaml_text(rows,aprs):
    rows=list(rows)
    include=aprs.get('enabled')
    if include:
        rows.insert(0,{'Mode':'Analog FM','Name':'APRS VA','RX Frequency':aprs['frequency_mhz'],'TX Frequency':aprs['frequency_mhz'],'Bandwidth':'25'})
    if not 1<=len(rows)<=1024:raise ValueError('Export 1–1024 channels including APRS')
    names=set();groups={};channels=[]
    for i,r in enumerate(rows,1):
        check(r)
        name=r['Name']
        if name.casefold() in names:raise ValueError('Duplicate name: '+name)
        names.add(name.casefold())
        mode=r['Mode']
        digital=mode!='Analog FM'
        ch=dict(id='ch'+str(i),name=name,rxFrequency=r['RX Frequency']+' MHz',txFrequency=r['TX Frequency']+' MHz',rxOnly=True)
        if digital:
            ch.update(colorCode=int(r.get('Color Code') or 1) if mode=='DMR' else 1,timeSlot='TS'+(r.get('Time Slot') or '1') if mode=='DMR' else 'TS1')
            if r.get('Talkgroup'):
                tg=int(r['Talkgroup'])
                ch['contact']=groups.setdefault(tg,'cont'+str(len(groups)+1))
            if mode in ('P25','NXDN'):
                value=int(r.get('NAC') or '293',16) if mode=='P25' else int(r.get('RAN') or 1)
                params=dict(rxNac=value,txNac=value) if mode=='P25' else dict(rxRan=value,txRan=value,rate9600=r.get('NXDN rate')!='4800')
                ch['radioFoundry']=dict(mode=mode,transmit=False,settings=params)
        else:
            ch['bandwidth']='Wide' if str(r.get('Bandwidth','')).startswith('25') else 'Narrow'
            if include and i==1:
                ch['aprs']='aprs1'
                if aprs.get('ctcss_hz')=='100.0':ch['txTone']={'ctcss':'100 Hz'}
        channels.append({'dmr' if digital else 'fm':ch})
    data={'contacts':[{'dmr':dict(id=v,name='TG '+str(k),type='GroupCall',number=k)} for k,v in groups.items()],'channels':channels,
          'zones':[dict(id='zone'+str(i//80+1),name='KMD '+str(i//80+1),A=['ch'+str(j+1) for j in range(i,min(i+80,len(rows)))],B=[]) for i in range(0,len(rows),80)]}
    if include:
        if len(aprs['path'].split(','))>2:raise ValueError('Use at most two APRS path entries')
        data['positioning']=[{'aprs':dict(id='aprs1',name='KMD APRS',source=aprs['callsign']+'-'+aprs['ssid'],revert='ch1',message=aprs['comment'],path=aprs['path'].split(','))}]
    def flow(x):
        if isinstance(x,dict):return '{'+', '.join(k+': '+flow(v) for k,v in x.items())+'}'
        if isinstance(x,list):return '['+', '.join(map(flow,x))+']'
        return json.dumps(x,ensure_ascii=False)
    return 'version: "0.15.1"\n'+''.join(k+':\n'+''.join('  - '+flow(x)+'\n' for x in v) for k,v in data.items() if v)
