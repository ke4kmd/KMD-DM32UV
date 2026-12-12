"""Observer-relative SGP4 predictions. Only public TLEs leave the cache folder."""
from datetime import datetime, timezone
from math import atan2, cos, sin, degrees, radians, hypot, sqrt
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread
from queue import Queue, Empty
from urllib.request import urlopen
from sgp4.api import Satrec, jday
from sgp4.io import verify_checksum

FEED='https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=tle'
CACHE=Path.home()/'.kmd-dm32uv'/'amateur.tle'

def parse(data):
    lines=[x.rstrip() for x in data.splitlines() if x.strip()]
    sats={}
    for i,b in enumerate(lines):
        if i and b.startswith('2 ') and lines[i-1].startswith('1 '):
            a=lines[i-1]
            if len(a)!=69 or len(b)!=69 or a[2:7]!=b[2:7]:continue
            try:
                verify_checksum(a,b)
                sat=Satrec.twoline2rv(a,b)
                name=lines[i-2].removeprefix('0 ') if i>=2 and not lines[i-2].startswith('2 ') else str(sat.satnum)
                if not sat.error:sats[sat.satnum]=(name,sat)
            except ValueError:continue
    if not sats:raise ValueError('No valid satellite elements found.')
    return list(sats.values())

def positions(sats,lat,lon,now):
    if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError('Enter valid latitude and longitude.')
    jd,fr=jday(now.year,now.month,now.day,now.hour,now.minute,now.second+now.microsecond/1e6)
    t=(jd+fr-2451545)/36525
    theta=radians((280.46061837+360.98564736629*(jd+fr-2451545)+.000387933*t*t-t*t*t/38710000+lon)%360)
    s,c=sin(radians(lat)),cos(radians(lat))
    n=6378.137/sqrt(1-.00669437999014*s*s)
    rows=[]
    for name,sat in sats:
        err,(x,y,z),_=sat.sgp4(jd,fr)
        if err:continue
        east=-sin(theta)*x+cos(theta)*y
        radial=cos(theta)*x+sin(theta)*y-n*c
        z-=n*(1-.00669437999014)*s
        north=-s*radial+c*z
        up=c*radial+s*z
        el=degrees(atan2(up,hypot(east,north)))
        az=degrees(atan2(east,north))%360
        age=jd+fr-sat.jdsatepoch-sat.jdsatepochF
        rows.append((el,name,az,hypot(north,east,up),age))
    return sorted(rows,reverse=True)

class Tracker:
    def __init__(self,frame,root):
        self.frame=frame
        self.root=root
        self.sats=[]
        self.pending=Queue()
        self.lat=tk.StringVar()
        self.lon=tk.StringVar()
        bar=ttk.Frame(frame);bar.pack(fill='x',pady=9)
        for label,var in [('Latitude',self.lat),('Longitude',self.lon)]:
            ttk.Label(bar,text=label).pack(side='left',padx=5)
            ttk.Entry(bar,width=11,textvariable=var).pack(side='left')
        self.button=ttk.Button(bar,text='Refresh CelesTrak',command=self.refresh)
        self.button.pack(side='left',padx=6)
        ttk.Button(bar,text='Import TLE',command=self.open).pack(side='left')
        self.status=ttk.Label(frame,text='Enter coordinates and refresh or import satellite elements.')
        self.status.pack(anchor='w',padx=8,pady=6)
        self.sky=tk.Canvas(frame,width=380,height=410,bg='#0b2137',highlightthickness=0)
        self.sky.pack(side='left',fill='both',expand=True)
        table=ttk.Frame(frame);table.pack(side='left',fill='both',expand=True)
        cols=['Satellite','Azimuth','Elevation','Range km','TLE age']
        self.list=ttk.Treeview(table,columns=cols,show='headings')
        for k,w in zip(cols,[174,76,80,85,82]):
            self.list.heading(k,text=k);self.list.column(k,width=w,anchor='w')
        scroll=ttk.Scrollbar(table,command=self.list.yview)
        self.list.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.list.pack(fill='both',expand=True)
        self.list.tag_configure('up',background='#d6f7e7')
        self.list.tag_configure('old',foreground='#ad391a')
        if CACHE.exists():
            try:self.sats=parse(CACHE.read_text())
            except Exception:pass
        self.tick()

    def open(self):
        path=filedialog.askopenfilename(title='Open TLE orbital elements')
        if path:
            try:self.sats=parse(Path(path).read_text(encoding='utf-8-sig'))
            except Exception as exc:messagebox.showerror('Satellite data',str(exc))

    def refresh(self):
        self.button.configure(state='disabled')
        def worker():
            try:
                with urlopen(FEED,timeout=15) as f:data=f.read(2000000).decode('ascii')
                sats=parse(data)
                CACHE.parent.mkdir(exist_ok=True)
                CACHE.write_text(data)
                self.pending.put(sats)
            except Exception as exc:self.pending.put(str(exc))
        Thread(target=worker,daemon=True).start()

    def tick(self):
        self.root.after(1000,self.tick)
        try:
            got=self.pending.get_nowait()
            self.button.configure(state='normal')
            if isinstance(got,str):messagebox.showerror('Satellite refresh',got)
            else:self.sats=got
        except Empty:pass
        if not self.frame.winfo_viewable():return
        g=self.sky;g.delete('all')
        x,y=g.winfo_width()/2,g.winfo_height()/2
        radius=max(1,min(x,y)-39)
        for frac in (1,2/3,1/3):
            r=frac*radius;g.create_oval(x-r,y-r,x+r,y+r,outline='#44718d')
        for a,l in enumerate('NESW'):
            dx,dy=sin(radians(a*90)),-cos(radians(a*90))
            g.create_line(x,y,x+radius*dx,y+radius*dy,fill='#44718d')
            g.create_text(x+(radius+17)*dx,y+(radius+17)*dy,text=l,fill='white')
        now=datetime.now(timezone.utc)
        try:rows=positions(self.sats,float(self.lat.get()),float(self.lon.get()),now)
        except ValueError:
            self.list.delete(*self.list.get_children())
            self.status.configure(text=f'{len(self.sats)} satellites loaded. Enter latitude and longitude in degrees. West is negative.')
            return
        if not rows:
            self.list.delete(*self.list.get_children())
            self.status.configure(text='Refresh CelesTrak or import a current TLE file.')
            return
        self.status.configure(text=f"{now:%H:%M:%S} UTC    •    SGP4 estimates    •    {sum(a[0]>=0 for a in rows)} above horizon    •    Red = elements over 14 days old or dated ahead")
        valid=set()
        for i,(el,name,az,dist,age) in enumerate(rows):
            old=age>14 or age < -1
            tag='old' if old else 'up' if el>=0 else ''
            vals=(name,f'{az:.1f}°',f'{el:+.1f}°',round(dist),f'{age:.1f} d')
            key=str(i);valid.add(key)
            if self.list.exists(key):self.list.item(key,values=vals,tags=(tag,))
            else:self.list.insert('','end',iid=key,values=vals,tags=(tag,))
            if el>=0:
                r=radius*(1-el/90);u=x+r*sin(radians(az));v=y-r*cos(radians(az))
                color='#ff937f' if old else '#55e7be'
                g.create_oval(u-4,v-4,u+4,v+4,fill=color)
                if i<5:g.create_text(u,v-14,text=name[:15],fill=color)
        for k in set(self.list.get_children())-valid:self.list.delete(k)
