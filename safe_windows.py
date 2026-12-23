"""Owner-confirmed ordinary window selection and actions. No background capture."""
import ctypes, json
from pathlib import Path
SAFE={'notepad.exe','calculatorapp.exe','calc.exe','chrome.exe','msedge.exe','firefox.exe','mspaint.exe','explorer.exe','winword.exe','excel.exe','powerpnt.exe'}
BLOCKED_TITLE=('password','credential','sign in','security','windows security','administrator','парол','безопасност','администратор','chatgpt','codex','powershell','terminal')

def selected(app):
    import win32gui,win32process,psutil
    app=app.casefold()
    if app not in SAFE:raise ValueError('This public alpha permits only named ordinary apps.')
    rows=[]
    def visit(h,_):
        if not win32gui.IsWindowVisible(h):return
        pid=win32process.GetWindowThreadProcessId(h)[1]
        try:name=psutil.Process(pid).name().casefold()
        except (psutil.Error,OSError):return
        title=win32gui.GetWindowText(h)
        if name==app and title and not any(s in title.casefold() for s in BLOCKED_TITLE):rows.append({'handle':h,'pid':pid,'title':title,'app':name})
    win32gui.EnumWindows(visit,None)
    return rows

def approved_action(args,folder):
    from bridge import exact_window,capture_one
    import win32gui,win32con
    if args.operation=='list':return {'ok':True,'windows':selected(args.app)}
    matches=[r for r in selected(args.app) if r['handle']==args.handle and r['pid']==args.pid]
    if len(matches)!=1:raise RuntimeError('No unique ordinary target window.')
    r=matches[0]
    prompt=f"Allow one action: {args.operation}\nApp: {r['app']}\nWindow: {r['title']}\nClose this dialog to decline."
    if ctypes.windll.user32.MessageBoxW(0,prompt,'Emilia Bridge — owner confirmation',0x1|0x30|0x40000)!=1:
        return {'ok':False,'status':'declined'}
    exact_window(r['handle'],r['pid'],r['title'])
    if args.operation=='capture':
        folder.mkdir(parents=True,exist_ok=True)
        return {'ok':True,'image':str(folder/capture_one(r['handle'],r['pid'],r['title'],folder/'selected-window.png'))}
    mapping={'minimize':win32con.SW_MINIMIZE,'restore':win32con.SW_RESTORE,'maximize':win32con.SW_MAXIMIZE}
    win32gui.ShowWindow(r['handle'],mapping[args.operation]);return {'ok':True,'operation':args.operation}
