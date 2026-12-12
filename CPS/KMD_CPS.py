"""Independent KMD CPS v0.4.0 BETA offline editor with optional APRS.fi lookup. No CHIRP dependencies or radio protocol."""
import csv, json, shutil, tkinter as tk
import urllib.parse, urllib.request, urllib.error, datetime, re
from tkinter import ttk, filedialog, messagebox, colorchooser
from pathlib import Path
VERSION='0.4.0 BETA'; MAX_CONTACTS=150000
FIELDS=['Name','RX Frequency','TX Frequency','Mode','Bandwidth','Power','Color Code','Time Slot','Talkgroup','NAC','RAN','NXDN rate','Notes']
from panel import Panel
from bridge import MODES,check
import webbrowser
class KMD(Panel):
 def __init__(self,root):
  self.root=root;root.title(f'KMD DM-32UV CPS v{VERSION} — OFFLINE DEVELOPMENT');root.geometry('1230x735')
  self.channels=[];self.contacts=[];self.aprs_inbox=[];self.project=None;self.aprs_defaults={'enabled':False,'callsign':'','ssid':'9','frequency_mhz':'144.390','ctcss_hz':'100.0','path':'WIDE1-1,WIDE2-1','symbol':'/>','comment':'KMD DM-32UV','beacon_interval_min':'10','latitude':'','longitude':'','tx_delay_ms':'300'};self.bg='#FFFFFF';self.mode=tk.StringVar(value='Original');self.bright=tk.IntVar(value=80)
  self.bar=bar=ttk.Frame(root);bar.pack(fill='x',padx=8,pady=5)
  self.status=tk.StringVar(value='KMD extension   •   Use Baofeng CPS for stock radios. YAML exports are receive-only.')
  self.statusbar=ttk.Label(root,textvariable=self.status);self.statusbar.pack(side='bottom',fill='x',padx=12,pady=4)
  for name,fun in [('Baofeng CPS',self.factory),('New',self.new),('Open',self.open),('Save',self.save),('Backup',self.backup),('Import CSV',self.import_channels),('Export CSV',self.export_channels),('Validate',self.validate),('Export YAML',self.export_rf),('RF editor',lambda:webbrowser.open('https://radiofoundry.org/codeplug/'))]:ttk.Button(bar,text=name,command=fun).pack(side='left',padx=2)
  tabs=self.layout(root)
  ch=ttk.Frame(tabs);tabs.add(ch,text='Channels');self.tree=ttk.Treeview(ch,columns=FIELDS,show='headings',height=14)
  for f,w in zip(FIELDS,[135,105,105,95,90,72,95,80,85,55,55,90,180]):self.tree.heading(f,text=f);self.tree.column(f,width=w,stretch=False)
  sx=ttk.Scrollbar(ch,orient='horizontal',command=self.tree.xview);sx.pack(side='bottom',fill='x')
  sy=ttk.Scrollbar(ch,command=self.tree.yview);sy.pack(side='right',fill='y')
  self.tree.config(xscrollcommand=sx.set,yscrollcommand=sy.set)
  self.tree.bind('<Double-1>',lambda e:self.edit())
  self.tree.pack(fill='both',expand=True)
  row=ttk.Frame(ch);row.pack(fill='x',pady=5)
  for name,fun in [('Add Channel',self.add),('Edit Selected',self.edit),('Delete Selected',self.delete),('Add CB 1–40 RX',lambda:self.add_band('CB')),('Add 223.500 RX',lambda:self.add_band('220'))]:ttk.Button(row,text=name,command=fun).pack(side='left',padx=3)
  ct=ttk.Frame(tabs);tabs.add(ct,text='DMR Contacts');ttk.Label(ct,text='CSV data-row limit: 150,000. Import/export here is an offline project function, NOT a radio transfer.').pack(anchor='w',pady=12)
  for name,fun in [('Import DMR Contacts CSV',self.import_contacts),('Export DMR Contacts CSV',self.export_contacts)]:ttk.Button(ct,text=name,command=fun).pack(anchor='w',pady=5)
  self.contact_info=ttk.Label(ct,text='Contacts loaded: 0');self.contact_info.pack(anchor='w',pady=10)
  dp=ttk.Frame(tabs);tabs.add(dp,text='Display Preview')
  modes=ttk.Frame(dp);modes.pack(pady=12)
  for m in ['Original','Daylight','High Contrast','Night','Custom']:ttk.Radiobutton(modes,text=m,variable=self.mode,value=m,command=self.preview).pack(side='left',padx=8)
  ttk.Button(dp,text='Choose Custom Background',command=self.pick).pack()
  ttk.Label(dp,text='Brightness preference — preview only').pack(pady=5)
  ttk.Scale(dp,from_=10,to=100,variable=self.bright,command=lambda _:self.preview()).pack(fill='x',padx=90)
  self.screen=tk.Label(dp,font=('Consolas',19,'bold'),height=7,relief='ridge');self.screen.pack(pady=18)
  ap=ttk.Frame(tabs);tabs.add(ap,text='Analog APRS (Planning)')
  ttk.Label(ap,text='North America • 144.390 MHz • 100.0 Hz TX tone for Voice Alert. Packet reception stays open.',foreground='#9A3100').pack(anchor='w',padx=12,pady=9)
  self.aprs_entries={};settings=ttk.Frame(ap);settings.pack(anchor='nw',padx=12)
  for idx,(key,label) in enumerate([('callsign','Callsign'),('ssid','SSID (0-15)'),('frequency_mhz','APRS frequency MHz'),('ctcss_hz','Voice Alert TX tone (Hz)'),('path','Digipeater path'),('symbol','APRS symbol code'),('comment','Beacon comment'),('beacon_interval_min','Beacon interval (minutes)'),('latitude','Latitude (decimal degrees)'),('longitude','Longitude (decimal degrees)'),('tx_delay_ms','TX delay (ms)')]):
   ttk.Label(settings,text=label).grid(row=idx,column=0,sticky='w',padx=4,pady=3)
   entry=ttk.Combobox(settings,width=38,values=['100.0','Off']) if key=='ctcss_hz' else ttk.Entry(settings,width=40)
   entry.insert(0,self.aprs_defaults[key]);entry.grid(row=idx,column=1,padx=4,pady=3);self.aprs_entries[key]=entry
  self.aprs_enabled=tk.BooleanVar(value=False);ttk.Checkbutton(ap,text='Include the APRS channel and position profile in YAML',variable=self.aprs_enabled).pack(anchor='w',padx=12,pady=6)
  ttk.Button(ap,text='Validate APRS Plan',command=self.validate_aprs).pack(anchor='w',padx=12,pady=6)
  self.aprs_result=ttk.Label(ap,text='Set the beacon interval, symbol, delay and TX tone on the radio as well. Automatic transmission stays off by default.',wraplength=950);self.aprs_result.pack(anchor='w',padx=12,pady=6)
  inbox=ttk.Frame(tabs);tabs.add(inbox,text='APRS Full Screen Preview')
  ttk.Label(inbox,text='APRS station viewer   •   Imported or sample data   •   Use the radio for live RF packets',foreground='#9A3100').pack(anchor='w',padx=10,pady=7)
  ir=ttk.Frame(inbox);ir.pack(fill='x',padx=10)
  ttk.Button(ir,text='Load Sample Stations',command=self.load_aprs_samples).pack(side='left',padx=3)
  ttk.Button(ir,text='Import APRS Messages JSON',command=self.import_aprs_inbox).pack(side='left',padx=3)
  ttk.Button(ir,text='Export APRS Messages JSON',command=self.export_aprs_inbox).pack(side='left',padx=3)
  content=ttk.Frame(inbox);content.pack(fill='both',expand=True,padx=10,pady=8)
  self.aprs_list=tk.Listbox(content,width=31,font=('Consolas',12));self.aprs_list.pack(side='left',fill='y');self.aprs_list.bind('<<ListboxSelect>>',self.show_aprs_message)
  self.aprs_display=tk.Text(content,width=60,height=20,font=('Consolas',13),bg='#07192A',fg='#F3F9FF',wrap='word',state='disabled');self.aprs_display.pack(side='left',fill='both',expand=True,padx=10)
  self.load_aprs_samples()
  fi=ttk.Frame(tabs);tabs.add(fi,text='APRS.fi Lookup')
  ttk.Label(fi,text='Internet station lookup via official APRS.fi HTTPS API. No radio read/write or message transmit.',foreground='#9A3100').pack(anchor='w',padx=12,pady=8)
  frm=ttk.Frame(fi);frm.pack(anchor='w',padx=12,pady=8)
  ttk.Label(frm,text='Station callsign / SSID').grid(row=0,column=0,sticky='w',pady=4)
  self.fi_call=ttk.Entry(frm,width=30);self.fi_call.grid(row=0,column=1,padx=8)
  ttk.Label(frm,text='Your APRS.fi API key').grid(row=1,column=0,sticky='w',pady=4)
  self.fi_key=ttk.Entry(frm,width=45,show='*');self.fi_key.grid(row=1,column=1,padx=8)
  ttk.Button(frm,text='Look Up Station (Internet)',command=self.lookup_aprsfi).grid(row=2,column=1,sticky='w',pady=8)
  self.fi_result=tk.Text(fi,width=85,height=17,wrap='word',state='disabled');self.fi_result.pack(fill='both',expand=True,padx=12,pady=8)
  ttk.Label(fi,text='Data source: aprs.fi — https://aprs.fi/  |  API key stays in memory, not in saved project files.\nResults may be delayed, incomplete or inaccurate. Lookup is manual; no background polling.',wraplength=850).pack(anchor='w',padx=12,pady=8)
  about=ttk.Frame(tabs);tabs.add(about,text='About / Safety');ttk.Label(about,text='KMD CPS is original standalone Python/Tkinter code. No CHIRP components are used.\n\nRadio protocol and native codeplug format are NOT implemented.\nNever flash a firmware file using this app.\nExport receive-only YAML for RadioFoundry. Stock files stay in Baofeng CPS.',justify='left',font=('Arial',12)).pack(anchor='nw',padx=20,pady=20)
  self.menus();self.preview()
 def lookup_aprsfi(self):
  call=self.fi_call.get().strip().upper();key=self.fi_key.get().strip()
  if not re.fullmatch(r'[A-Z0-9]{1,6}(?:-(?:[0-9]|1[0-5]))?',call):
   messagebox.showerror('APRS.fi','Enter a valid callsign with optional SSID 0-15.');return
  if not key:
   messagebox.showerror('APRS.fi','Enter your own APRS.fi API key.');return
  self.fi_result.config(state='normal');self.fi_result.delete('1.0','end');self.fi_result.insert('end','Requesting APRS.fi station data...');self.fi_result.config(state='disabled');self.root.update_idletasks()
  try:
   params=urllib.parse.urlencode({'name':call,'what':'loc','apikey':key,'format':'json'})
   req=urllib.request.Request('https://api.aprs.fi/api/get?'+params,headers={'User-Agent':'KMD-CPS/0.4.0 BETA (+https://aprs.fi/)'})
   with urllib.request.urlopen(req,timeout=6) as resp:
    if resp.status!=200:raise ValueError('HTTP '+str(resp.status))
    payload=resp.read(200000)
   data=json.loads(payload)
   if data.get('result')!='ok':raise ValueError(str(data.get('description') or 'API returned failure'))
   entries=data.get('entries',[])
   if not entries:raise ValueError('No station found (or no recent position data)')
   e=entries[0]
   def val(k):return str(e.get(k,'not provided'))
   try:stamp=datetime.datetime.fromtimestamp(int(e['lasttime']),datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
   except (ValueError,KeyError,TypeError,OverflowError):stamp='not provided'
   lines=['APRS.fi STATION LOOKUP — '+call,'Source: https://aprs.fi/','', 'Callsign: '+val('name'),'APRS icon: '+val('symbol'),'Latitude: '+val('lat'),'Longitude: '+val('lng'),'Speed: '+val('speed')+' km/h','Course: '+val('course')+' degrees','Altitude: '+val('altitude')+' m','Comment: '+val('comment'),'Status: '+val('status'),'Path: '+val('path'),'Last heard: '+stamp,'','This is APRS.fi data, not a live radio reception.']
   self.fi_result.config(state='normal');self.fi_result.delete('1.0','end');self.fi_result.insert('end','\n'.join(lines));self.fi_result.config(state='disabled')
   self.aprs_inbox.append({'source':'APRS.fi internet lookup (not radio)','callsign':val('name'),'symbol':val('symbol'),'kind':'Internet station lookup','message':val('comment'),'latitude':val('lat'),'longitude':val('lng'),'course':val('course'),'speed':val('speed')+' km/h','altitude':val('altitude')+' m','timestamp':stamp})
   self.refresh_aprs_inbox();self.status.set('APRS.fi station lookup completed: '+call)
  except (urllib.error.URLError,ValueError,TimeoutError,json.JSONDecodeError) as exc:
   self.fi_result.config(state='normal');self.fi_result.delete('1.0','end');self.fi_result.insert('end','Lookup failed: '+str(exc));self.fi_result.config(state='disabled');self.status.set('APRS.fi lookup failed')
 def load_aprs_samples(self):
  self.aprs_inbox=[
   {'source':'Analog AX.25 (sample)','callsign':'N0CALL-9','symbol':'/>','kind':'Position','message':'Testing mobile position beacon','latitude':'35.2271','longitude':'-80.8431','course':'270','speed':'18 kt','altitude':'not provided','timestamp':'sample'},
   {'source':'Digital APRS (sample; protocol unverified)','callsign':'K1ABC-7','symbol':'/-','kind':'Message','message':'Meeting at the park?','latitude':'not provided','longitude':'not provided','course':'not provided','speed':'not provided','altitude':'not provided','timestamp':'sample'},
   {'source':'Analog AX.25 (sample)','callsign':'W4XYZ-1','symbol':'/#','kind':'Weather/Status','message':'Weather station online','latitude':'35.1000','longitude':'-80.7000','course':'not provided','speed':'not provided','altitude':'not provided','timestamp':'sample'}]
  self.refresh_aprs_inbox()
 def refresh_aprs_inbox(self):
  self.aprs_list.delete(0,'end')
  for m in self.aprs_inbox:self.aprs_list.insert('end',f"{m.get('callsign','UNKNOWN'):<12} {m.get('kind','Packet')}")
  if self.aprs_inbox:self.aprs_list.selection_set(0);self.show_aprs_message()
 def show_aprs_message(self,event=None):
  sel=self.aprs_list.curselection()
  if not sel:return
  m=self.aprs_inbox[sel[0]]
  lines=['KMD DM-32UV  |  APRS FULL SCREEN','='*38,f"STATION: {m.get('callsign','not provided')}",f"ICON: {m.get('symbol','not provided')}  ({m.get('kind','Packet')})",f"SOURCE: {m.get('source','not provided')}",'','MESSAGE / STATUS:',m.get('message','not provided'),'','POSITION:',f"Lat: {m.get('latitude','not provided')}",f"Lon: {m.get('longitude','not provided')}",'',f"Speed: {m.get('speed','not provided')}",f"Course: {m.get('course','not provided')}",f"Altitude: {m.get('altitude','not provided')}",f"Time: {m.get('timestamp','not provided')}",'','CPS VIEWER — NOT LIVE RADIO DATA']
  self.aprs_display.config(state='normal');self.aprs_display.delete('1.0','end');self.aprs_display.insert('1.0','\n'.join(lines));self.aprs_display.config(state='disabled')
 def import_aprs_inbox(self):
  path=filedialog.askopenfilename(filetypes=[('JSON','*.json')]);
  if not path:return
  try:
   obj=json.loads(Path(path).read_text(encoding='utf-8'))
   if not isinstance(obj,list) or len(obj)>5000 or any(not isinstance(x,dict) for x in obj):raise ValueError('Expected JSON array of up to 5000 station objects')
   self.aprs_inbox=[{str(k)[:60]:str(v)[:2000] for k,v in x.items()} for x in obj];self.refresh_aprs_inbox()
  except Exception as e:messagebox.showerror('APRS import',str(e))
 def export_aprs_inbox(self):
  path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')]);
  if path:Path(path).write_text(json.dumps(self.aprs_inbox,indent=2),encoding='utf-8')
 def new(self):self.channels=[];self.contacts=[];self.aprs_inbox=[];self.project=None;self.aprs_defaults={'enabled':False,'callsign':'','ssid':'9','frequency_mhz':'144.390','ctcss_hz':'100.0','path':'WIDE1-1,WIDE2-1','symbol':'/>','comment':'KMD DM-32UV','beacon_interval_min':'10','latitude':'','longitude':'','tx_delay_ms':'300'};self.load_aprs({});self.refresh_aprs_inbox();self.update_tree();self.contact_info.config(text='Contacts loaded: 0');self.status.set('New offline project')
 def add(self):self.form()
 def edit(self):
  sel=self.tree.selection()
  if sel:self.form(int(sel[0]))
 def delete(self):
  for i in sorted([int(x) for x in self.tree.selection()],reverse=True):del self.channels[i]
  self.update_tree()
 def form(self,index=None):
  win=tk.Toplevel(self.root);win.title('Channel editor');win.transient(self.root);win.grab_set();entries={};old=self.channels[index] if index is not None else {}
  for i,f in enumerate(FIELDS):
   ttk.Label(win,text=f).grid(row=i,column=0,sticky='w',padx=8,pady=3)
   if f=='Mode':
    w=ttk.Combobox(win,values=MODES,state='readonly');w.set(old.get(f,self.filter if self.filter in MODES else 'Analog FM'))
   elif f=='NXDN rate':
    w=ttk.Combobox(win,values=['9600','4800'],state='readonly');w.set(old.get(f) or '9600')
   else:w=ttk.Entry(win,width=35);w.insert(0,old.get(f,''))
   w.grid(row=i,column=1,padx=8,pady=3);entries[f]=w
  def submit():
   record={f:w.get().strip() for f,w in entries.items()}
   try:
    for f in ('RX Frequency','TX Frequency'):
     value=float(record[f]);assert 0<value<1000
    check(record)
    if record['Mode']=='DMR':
     cc=record['Color Code'];ts=record['Time Slot']
     if cc and not 0<=int(cc)<=15:raise ValueError('Color Code must be 0–15')
     if ts and int(ts) not in (1,2):raise ValueError('Time Slot must be 1 or 2')
   except (ValueError,AssertionError) as e:messagebox.showerror('Invalid channel',str(e) or 'Enter valid RX and TX frequencies in MHz');return
   if index is None:self.channels.append(record)
   else:self.channels[index]=record
   self.update_tree();win.destroy()
  ttk.Button(win,text='Save Channel',command=submit).grid(row=len(FIELDS),column=0,columnspan=2,pady=10)
 def update_tree(self):
  self.tree.delete(*self.tree.get_children())
  for i,rec in enumerate(self.channels):
   if self.visible(rec):self.tree.insert('', 'end',iid=str(i),values=[rec.get(f,'') for f in FIELDS],tags=(rec.get('Mode',''),))
 def payload(self):return {'format':'KMD_OFFLINE_PROJECT','version':VERSION,'channels':self.channels,'dmr_contacts':self.contacts,'observer':[self.tracker.lat.get(),self.tracker.lon.get()],'display':{'row_colors':self.colors,'mode':self.mode.get(),'background':self.bg,'brightness_preview':self.bright.get()},'analog_aprs':self.aprs_values(),'radio_programming_supported':False}
 def save(self):
  path=self.project or filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('KMD JSON','*.json')]);
  if path:Path(path).write_text(json.dumps(self.payload(),indent=2),encoding='utf-8');self.project=path;self.status.set('Saved offline project: '+path)
 def open(self):
  path=filedialog.askopenfilename(filetypes=[('KMD JSON','*.json')]);
  if not path:return
  try:
   obj=json.loads(Path(path).read_text(encoding='utf-8'))
   if obj.get('format')!='KMD_OFFLINE_PROJECT':raise ValueError('Not a KMD offline project')
   if len(obj.get('dmr_contacts',[]))>MAX_CONTACTS:raise ValueError('Contacts exceed limit')
   self.channels=obj.get('channels',[]);self.contacts=obj.get('dmr_contacts',[]);d=obj.get('display',{});self.mode.set(d.get('mode','Original'));self.bg=d.get('background','#FFFFFF');self.bright.set(d.get('brightness_preview',80));self.project=path;self.apply_colors(d.get("row_colors",{}));lat,lon=obj.get("observer",["",""]);self.tracker.lat.set(lat);self.tracker.lon.set(lon);self.load_aprs(obj.get('analog_aprs',{}));self.update_tree();self.preview();self.contact_info.config(text=f'Contacts loaded: {len(self.contacts):,}');self.status.set('Opened '+path)
  except Exception as e:messagebox.showerror('Open project',str(e))
 def backup(self):
  if not self.project:self.save()
  if self.project:
   dest=filedialog.asksaveasfilename(defaultextension='.json',initialfile='KMD_Project_Backup.json')
   if dest:shutil.copy2(self.project,dest);self.status.set('Project backup created (not a radio backup)')
 def import_channels(self):
  path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')]);
  if path:
   try:
    with open(path,newline='',encoding='utf-8-sig') as f:self.channels=[{k:v for k,v in r.items() if k in FIELDS} for r in csv.DictReader(f)]
    self.update_tree();self.status.set(f'Imported {len(self.channels):,} offline channels')
   except Exception as e:messagebox.showerror('Import',str(e))
 def export_channels(self):
  path=filedialog.asksaveasfilename(defaultextension='.csv')
  if path:
   with open(path,'w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(self.channels)
 def import_contacts(self):
  path=filedialog.askopenfilename(filetypes=[('CSV','*.csv')]);
  if not path:return
  try:
   with open(path,newline='',encoding='utf-8-sig') as f:
    reader=csv.DictReader(f)
    if not reader.fieldnames:raise ValueError('CSV must have a header')
    rows=[]
    for r in reader:
     if not any((v or '').strip() for v in r.values()):continue
     if len(rows)>=MAX_CONTACTS:raise ValueError('More than 150,000 contacts — import rejected')
     rows.append(r)
   self.contacts=rows;self.contact_info.config(text=f'Contacts loaded: {len(rows):,}');self.status.set('Imported contacts into offline project; radio format not verified')
  except Exception as e:messagebox.showerror('Contacts import',str(e))
 def export_contacts(self):
  if not self.contacts:messagebox.showinfo('Export','No contacts loaded');return
  path=filedialog.asksaveasfilename(defaultextension='.csv')
  if path:
   fields=list(self.contacts[0]);
   with open(path,'w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(self.contacts)
 def validate(self):
  problems=[]
  for i,r in enumerate(self.channels,1):
   try:check(r)
   except (KeyError,ValueError,TypeError) as e:problems.append(f'Channel {i}: {e}')
   for f in ('RX Frequency','TX Frequency'):
    try:assert 0<float(r.get(f,0))<1000
    except (ValueError,AssertionError):problems.append(f'Channel {i}: invalid {f}')
  if len(self.contacts)>MAX_CONTACTS:problems.append('DMR contacts exceed 150,000')
  problems.extend(self.aprs_problems() if self.aprs_enabled.get() else [])
  messagebox.showinfo('Offline validation','\n'.join(problems[:20]) if problems else f'Passed basic offline checks: {len(self.channels)} channels, {len(self.contacts)} contacts.\nRadio compatibility NOT verified.')
 def aprs_values(self):
  result={k:w.get().strip() for k,w in self.aprs_entries.items()};result['enabled']=self.aprs_enabled.get();return result
 def load_aprs(self,config):
  merged={**self.aprs_defaults,**config};self.aprs_enabled.set(bool(merged.get('enabled',False)))
  for k,w in self.aprs_entries.items():w.delete(0,'end');w.insert(0,str(merged.get(k,'')))
 def aprs_problems(self):
  import re
  a=self.aprs_values();problems=[]
  if not re.fullmatch(r'[A-Za-z0-9]{1,6}',a['callsign']):problems.append('APRS: callsign must be 1-6 letters/digits')
  try:
   if not 0<=int(a['ssid'])<=15:raise ValueError()
  except ValueError:problems.append('APRS: SSID must be 0-15')
  try:
   if not 100<=float(a['frequency_mhz'])<=500:raise ValueError()
  except ValueError:problems.append('APRS: frequency must be between 100 and 500 MHz (not a legality check)')
  for key,limit in [('beacon_interval_min',1),('tx_delay_ms',0)]:
   try:
    if int(a[key])<limit:raise ValueError()
   except ValueError:problems.append('APRS: invalid '+key)
  for key,limit in [('latitude',90),('longitude',180)]:
   try:
    if not -limit<=float(a[key])<=limit:raise ValueError()
   except ValueError:problems.append('APRS: '+key+' must be a decimal coordinate')
  if a['ctcss_hz'] not in ('Off','100.0'):problems.append('Select Off or 100.0 Hz')
  if len(a['comment'])>43:problems.append('APRS: comment must be 43 characters or fewer for this project profile')
  if not re.fullmatch(r'[A-Za-z0-9-]+(?:,[A-Za-z0-9-]+)*',a['path']):problems.append('APRS: path must be comma-separated aliases')
  return problems
 def validate_aprs(self):
  problems=self.aprs_problems();self.aprs_result.config(text='; '.join(problems) if problems else 'Offline APRS configuration checks passed. No packet generated or transmitted; radio support unverified.')
  self.status.set('APRS planning validation: '+('issues found' if problems else 'passed offline checks'))
 def pick(self):
  result=colorchooser.askcolor(color=self.bg)
  if result[1]:self.bg=result[1];self.mode.set('Custom');self.preview()
 def preview(self):
  mode=self.mode.get();bg={'Original':'#08131E','Daylight':'#FFFFFF','High Contrast':'#FFFF00','Night':'#000000','Custom':self.bg}.get(mode,'#08131E')
  try:rgb=[int(bg[i:i+2],16) for i in (1,3,5)];fg='#000000' if sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))>130 else '#FFFFFF'
  except Exception:bg='#08131E';fg='#FFFFFF'
  self.screen.config(bg=bg,fg=fg,text=f'KMD DM-32UV\nDMR  433.87638\nMENU     A/B\nBrightness preview: {self.bright.get()}%')
if __name__=='__main__':
 root=tk.Tk();KMD(root);root.mainloop()
