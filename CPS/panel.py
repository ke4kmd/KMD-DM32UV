from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, colorchooser, filedialog
import os,sys,subprocess,webbrowser
from bridge import MODES,yaml_text,check
from tracker import Tracker

DEFAULTS={'Analog FM':'#e6f5ef','DMR':'#e4efff','P25':'#f2eaff','NXDN':'#fff0d7'}
CB=[26965,26975,26985,27005,27015,27025,27035,27055,27065,27075,27085,27105,27115,27125,27135,27155,27165,27175,27185,27205,27215,27225,27255,27235,27245]+list(range(27265,27406,10))

def presets(band):
    pairs=[('CB %02d AM'%i,hz/1000) for i,hz in enumerate(CB,1)] if band=='CB' else [('1.25 m RX',223.500)]
    return [{'Name':n,'Mode':'Analog FM','RX Frequency':f'{f:.3f}','TX Frequency':f'{f:.3f}','Notes':'RX only • '+('AM on KMD firmware' if band=='CB' else 'FM')} for n,f in pairs]

class Panel:
 def factory(self):
  base=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
  file=base.parent/'KMD-CPS'/'DMR CPS.exe'
  if not file.exists():
   file=filedialog.askopenfilename(title='Locate your installed DMR CPS.exe',filetypes=[('Baofeng CPS','DMR CPS.exe')])
   if not file:return
  try:subprocess.Popen([str(file)],cwd=str(Path(file).parent))
  except OSError as e:messagebox.showerror('Baofeng CPS',str(e))

 def layout(self,root):
  self.colors=DEFAULTS.copy();self.filter=None
  self.nav=ttk.Treeview(root,show='tree',selectmode='browse')
  self.nav.column('#0',width=196,stretch=False)
  self.nav.pack(side='left',fill='y',padx=(10,4),pady=6)
  body=ttk.Frame(root);body.pack(side='left',fill='both',expand=True,padx=(0,10),pady=6)
  self.title=tk.Label(body,bg='#154977',fg='white',font=('Segoe UI',12,'bold'),anchor='w',padx=12,pady=7)
  self.title.pack(fill='x')
  ttk.Style().layout('KMD.TNotebook.Tab',[])
  self.tabs=ttk.Notebook(body,style='KMD.TNotebook');self.tabs.pack(fill='both',expand=True)
  return self.tabs

 def menus(self):
  nav=self.nav
  nav.insert('','end','home',text='KMD DM-32UV',open=True)
  self.pages={}
  for branch,items in [('Public',[('All channels',0),('Display',2),('Row colors',7)]),('Digital',[('DMR',0),('P25',0),('NXDN',0),('CSV contacts',1)]),('Analog',[('Analog FM',0),('APRS',4),('APRS setup',3),('APRS.fi',5),('1.25 m · RX',0),('CB AM · RX',0)]),('Satellites',[('Sky view',8)]),('Help',[('About',6)])]:
   nav.insert('home','end',branch,text=branch,open=True)
   for label,n in items:
    nav.insert(branch,'end',label,text=label);self.pages[label]=n
  colors=ttk.Frame(self.tabs);self.tabs.add(colors,text='Colors')
  ttk.Label(colors,text='Channel row colors',font=('Segoe UI',14,'bold')).pack(anchor='w',padx=16,pady=15)
  self.swatches={}
  for mode in MODES:
   b=tk.Button(colors,text=mode+'    •    Choose color',anchor='w',width=34,padx=12,pady=8,command=lambda m=mode:self.choose(m))
   b.pack(anchor='w',padx=16,pady=4);self.swatches[mode]=b
  ttk.Button(colors,text='Restore defaults',command=lambda:self.apply_colors({})).pack(anchor='w',padx=16,pady=12)
  sat=ttk.Frame(self.tabs);self.tabs.add(sat,text='Satellites')
  self.tracker=Tracker(sat,self.root)
  self.apply_colors({})
  nav.bind('<<TreeviewSelect>>',self.navigate)
  nav.selection_set('All channels')
  self.root.bind('<F11>',lambda e:self.full(not self.fullscreen))
  self.root.bind('<Escape>',lambda e:self.full(False))
  self.fullscreen=False

 def navigate(self,event=None):
  if not self.nav.selection():return
  label=self.nav.selection()[0]
  if label=='Satellites':label='Sky view'
  if label not in self.pages:return
  self.filter=label if label in MODES or label.endswith('RX') else None
  self.title.config(text=label+'    /    KMD DM-32UV')
  self.tabs.select(self.pages[label])
  self.update_tree()
  if label in ('APRS','Sky view'):self.full(True)

 def full(self,on):
  self.fullscreen=on
  self.root.attributes('-fullscreen',on)
  if on:
   self.nav.pack_forget();self.bar.pack_forget()
   self.title.config(text=self.title.cget('text').split('   •')[0]+'   •   Esc to return')
  else:
   self.title.config(text=self.title.cget('text').split('   •')[0])
   self.bar.pack(side='top',fill='x',before=self.statusbar,pady=5,padx=8)
   self.nav.pack(side='left',fill='y',before=self.title.master,padx=(10,4),pady=6)
 def choose(self,mode):
  color=colorchooser.askcolor(self.colors[mode],parent=self.root)[1]
  if color:self.apply_colors({**self.colors,mode:color})
 def apply_colors(self,values):
  for mode,base in DEFAULTS.items():
   color=values.get(mode,base)
   try:r,g,b=self.root.winfo_rgb(color)
   except (tk.TclError,TypeError):color=base;r,g,b=self.root.winfo_rgb(base)
   fg='#132438' if (.299*r+.587*g+.114*b)>31500 else '#ffffff'
   self.colors[mode]=color
   self.tree.tag_configure(mode,background=color,foreground=fg)
   self.swatches[mode].config(bg=color,fg=fg)
 def add_band(self,band):
  names={r.get('Name') for r in self.channels}
  self.channels.extend(x for x in presets(band) if x['Name'] not in names)
  self.nav.selection_set('CB AM · RX' if band=='CB' else '1.25 m · RX')
  self.update_tree()
 def visible(self,r):
  if self.filter is None:return True
  if self.filter in MODES:return self.filter==r.get('Mode')
  try:f=float(r.get('RX Frequency',''))
  except (ValueError,TypeError):return False
  return 26.965<=f<=27.405 if self.filter.startswith('CB') else 222<=f<=225
 def export_rf(self):
  try:
   if self.aprs_enabled.get() and self.aprs_problems():raise ValueError('\n'.join(self.aprs_problems()))
   data=yaml_text(self.channels,self.aprs_values())
   path=filedialog.asksaveasfilename(defaultextension='.yaml',initialfile='KMD-DM32UV.yaml')
   if path:
    Path(path).write_text(data,encoding='utf-8')
    self.status.set('Receive-only YAML saved. Review in RadioFoundry before writing. Keep your radio backup.')
  except Exception as exc:messagebox.showerror('RadioFoundry export',str(exc))
