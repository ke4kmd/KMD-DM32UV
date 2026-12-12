"""Make a separate KMD copy of the user's installed Baofeng CPS. No registry changes."""
from pathlib import Path
import shutil

def replace(text, section, key, value):
    current=None
    out=[]
    hits=0
    for line in text.splitlines(keepends=True):
        if line.startswith(b'['):
            current=line.strip()
        if current==b'['+section+b']' and line.startswith(key+b'='):
            line=key+b'='+value+line[len(line.rstrip(b'\r\n')):]
            hits+=1
        out.append(line)
    if hits!=1:
        raise ValueError('Unsupported CPS resource: '+section.decode()+' / '+key.decode())
    return b''.join(out)

def prepare(src,dest):
    src=Path(src).resolve()
    dest=Path(dest).resolve()
    if dest.exists() or src in dest.parents:
        raise ValueError('Choose a new folder outside the original installation.')
    lang=(src/'en.bf').read_bytes()
    cfg=(src/'cps.ini').read_bytes()
    if not (src/'DMR CPS.exe').is_file() or b'[LeftItem1]' not in lang:
        raise ValueError('Select the folder containing DMR CPS.exe, en.bf and cps.ini.')
    for section,key,value in [(b'LeftRoot',b'0',b'KMD DM-32UV'),(b'MENU',b'Help_About',b'About KMD DM-32UV'),(b'Resource',b'100',b'About KMD DM-32UV'),(b'MENU',b'Tool_Picture',b'KMD Power On Picture')]:
        lang=replace(lang,section,key,value)
    cfg=replace(cfg,b'function',b'lang',b'en')
    dest.mkdir(parents=True)
    for file in src.iterdir():
        if file.is_file() and (file.name.lower() in ('dmr cps.exe','convert.exe','cn.bf','autodata.ini','serial.lib') or file.suffix.lower()=='.dll'):
            shutil.copyfile(file,dest/file.name)
    (dest/'en.bf').write_bytes(lang)
    (dest/'cps.ini').write_bytes(cfg)
    return dest/'DMR CPS.exe'

if __name__=='__main__':
    import tkinter as tk
    from tkinter import filedialog,messagebox
    root=tk.Tk()
    root.withdraw()
    source=filedialog.askdirectory(title='Select the installed Baofeng CPS folder')
    if source:
        parent=filedialog.askdirectory(title='Choose a destination for the new KMD folder')
        if parent:
            try:
                app=prepare(source,Path(parent)/'KMD DM-32UV')
                messagebox.showinfo('KMD copy created',f'Open {app}\nYour original installation is unchanged.')
            except Exception as exc:
                messagebox.showerror('Could not prepare KMD copy',str(exc))
