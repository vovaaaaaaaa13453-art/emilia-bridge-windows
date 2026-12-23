"""Local-only, owner-invoked automation demonstrations. No remote listener."""
from __future__ import annotations
import argparse, importlib.metadata, json, os, platform, subprocess, sys, tempfile, time, uuid
from pathlib import Path
ROOT = Path(__file__).resolve().parent
# Process package .pth files when using the official embeddable runtime.
import site
embedded = ROOT / "python" / "Lib" / "site-packages"
if embedded.is_dir(): site.addsitedir(str(embedded))
OUTPUT = ROOT / 'output'
EXPECTED = {'pywin32':'312','pywinauto':'0.6.9','comtypes':'1.5.0','playwright':'1.66.1','windows-capture':'2.0.1','pyaudiowpatch':'0.2.12.7','pycaw':'20260927'}

def doctor():
    report={'platform':platform.platform(),'python':platform.python_version(),'dependencies':{},'remote_listener':False}
    for name,expected in EXPECTED.items():
        try: version=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: version=None
        report['dependencies'][name]={'installed':version,'expected':expected,'ok':version==expected}
    report['ready']=os.name=='nt' and all(v['ok'] for v in report['dependencies'].values())
    return report

def outdir():
    OUTPUT.mkdir(exist_ok=True)
    p=OUTPUT/uuid.uuid4().hex[:12];p.mkdir();return p

def windows_only():
    if os.name!='nt':raise RuntimeError('This command requires Windows.')

def exact_window(hwnd,pid,expected_title):
    import win32gui,win32process
    if not win32gui.IsWindow(hwnd) or win32process.GetWindowThreadProcessId(hwnd)[1]!=pid or win32gui.GetWindowText(hwnd)!=expected_title:
        raise RuntimeError('Target window no longer matches. No action performed.')
    return hwnd

def capture_one(hwnd,pid,title,path):
    from windows_capture import WindowsCapture
    import threading
    exact_window(hwnd,pid,title)
    completion=threading.Event();cap=WindowsCapture(window_hwnd=hwnd,cursor_capture=False,draw_border=None)
    @cap.event
    def on_frame_arrived(frame,capture_control):
        try:exact_window(hwnd,pid,title);frame.save_as_image(str(path))
        finally:capture_control.stop();completion.set()
    @cap.event
    def on_closed():completion.set()
    ctl=cap.start_free_threaded()
    if not completion.wait(5):ctl.stop();raise TimeoutError('No frame')
    if not path.is_file():raise RuntimeError('No image returned')
    return path.name

def notepad_demo():
    windows_only();import win32gui,win32process
    from pywinauto import Desktop
    folder=outdir();file=folder/'Emilia synthetic note.txt';file.write_text('EMILIA BRIDGE TEST\n',encoding='utf-8')
    before={w.handle for w in Desktop(backend='uia').windows()}
    subprocess.Popen(['notepad.exe',str(file)])
    deadline=time.monotonic()+10
    while time.monotonic()<deadline:
        matches=[w for w in Desktop(backend='uia').windows() if w.handle not in before and file.stem in w.window_text()]
        if len(matches)==1:break
        time.sleep(.2)
    else:raise RuntimeError('New test Notepad not uniquely identified')
    w=matches[0];h=w.handle;p=win32process.GetWindowThreadProcessId(h)[1];title=w.window_text();exact_window(h,p,title)
    edit=w.descendants(control_type='Edit')
    if len(edit)!=1:raise RuntimeError('Expected Notepad edit field unavailable')
    text='EMILIA BRIDGE TEST — input verified';edit[0].set_edit_text(text)
    assert edit[0].get_value()==text
    title=w.window_text()
    if file.stem not in title:raise RuntimeError('Test note title changed unexpectedly')
    image=capture_one(h,p,title,folder/'notepad.png')
    return {'ok':True,'test_only':True,'image':str(folder/image),'note':'Test window left open; original files untouched.'}

def calculator_demo():
    windows_only();import win32process
    from pywinauto import Desktop
    folder=outdir();desktop=Desktop(backend='uia');before={w.handle for w in desktop.windows()}
    subprocess.Popen(['calc.exe']);deadline=time.monotonic()+12
    while time.monotonic()<deadline:
        matches=[w for w in desktop.windows() if w.handle not in before and w.window_text() in ('Calculator','Калькулятор')]
        if len(matches)==1:break
        time.sleep(.25)
    else:raise RuntimeError('New Calculator window not uniquely identified; close old Calculator before retrying')
    h=matches[0].handle;w=desktop.window(handle=h);p=win32process.GetWindowThreadProcessId(h)[1];title=w.window_text()
    for button in ('clearButton','num2Button','plusButton','num3Button','equalButton'):
        exact_window(h,p,title);control=w.child_window(auto_id=button,control_type='Button').wrapper_object();control.invoke()
    result=w.child_window(auto_id='CalculatorResults').wrapper_object().window_text()
    if not result.rstrip().endswith('5'):raise RuntimeError('Unexpected calculation result')
    image=capture_one(h,p,title,folder/'calculator.png')
    return {'ok':True,'result':5,'image':str(folder/image)}

def browser_demo():
    from playwright.sync_api import sync_playwright
    folder=outdir();upload=folder/'only-test.txt';upload.write_text('EMILIA TEST',encoding='utf-8')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=False,chromium_sandbox=True)
        try:
            context=browser.new_context(accept_downloads=True);page=context.new_page()
            page.set_content('''<title>Emilia test</title><input id="entry"><button id="counter" onclick="this.textContent=String(+this.textContent+1)">0</button><input id="file" type="file" onchange="document.querySelector('#file-status').textContent=this.files[0].name"><p id="file-status"></p><a download="test.txt" href="data:text/plain,EMILIA%20DOWNLOAD">Download</a>''')
            page.locator('#entry').fill('TEST');assert page.locator('#entry').input_value()=='TEST'
            b=page.locator('#counter');start=time.perf_counter()
            for i in range(10):b.click(timeout=3000);assert b.inner_text()==str(i+1)
            elapsed=time.perf_counter()-start
            page.locator('#file').set_input_files(str(upload));assert page.locator('#file-status').text_content()==upload.name
            with page.expect_download() as info:page.get_by_text('Download').click()
            download=folder/'download.txt';info.value.save_as(download);assert download.read_text()=='EMILIA DOWNLOAD'
            second=context.new_page();second.set_content('<title>Second synthetic tab</title>');assert second.title()=='Second synthetic tab';second.close()
            page.screenshot(path=str(folder/'browser.png'))
        finally:browser.close()
    return {'ok':True,'clicks_verified':10,'local_clicks_seconds':round(elapsed,3),'upload_download_tabs':True,'image':str(folder/'browser.png')}

def office_demo():
    windows_only();import win32com.client
    folder=outdir();word=excel=None
    try:
        word=win32com.client.DispatchEx('Word.Application');word.Visible=False;word.DisplayAlerts=0
        doc=word.Documents.Add();doc.Content.Text='EMILIA BRIDGE — SYNTHETIC TEST';doc.SaveAs2(str(folder/'test.docx'),16);doc.Close(False)
        excel=win32com.client.DispatchEx('Excel.Application');excel.Visible=False;excel.DisplayAlerts=False
        book=excel.Workbooks.Add();sheet=book.Worksheets(1);sheet.Range('A1:B1').Value=((2,3),);sheet.Range('C1').Formula='=A1+B1';assert sheet.Range('C1').Value==5
        book.SaveAs(str(folder/'test.xlsx'),51);book.Close(False)
        doc=word.Documents.Open(str(folder/'test.docx'),ReadOnly=True,AddToRecentFiles=False);assert 'SYNTHETIC TEST' in doc.Content.Text;doc.Close(False)
        book=excel.Workbooks.Open(str(folder/'test.xlsx'),ReadOnly=True);assert book.Worksheets(1).Range('C1').Value==5;book.Close(False)
    finally:
        if excel:excel.Quit()
        if word:word.Quit(False)
    return {'ok':True,'word_excel_verified':True,'synthetic_folder':str(folder)}

def audio_devices():
    windows_only();import pyaudiowpatch as p
    with p.PyAudio() as a:
        api=a.get_host_api_info_by_type(p.paWASAPI)
        output=[{'name':d['name'],'default':d['index']==api['defaultOutputDevice'],'rate':int(d['defaultSampleRate'])} for d in (a.get_device_info_by_index(i) for i in range(a.get_device_count())) if d['hostApi']==api['index'] and d['maxOutputChannels'] and not d['isLoopbackDevice']]
    return {'ok':True,'outputs':output,'no_recording':True}

COMMANDS={'doctor':doctor,'notepad-demo':notepad_demo,'calculator-demo':calculator_demo,'browser-demo':browser_demo,'office-demo':office_demo,'audio-devices':audio_devices}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=tuple(COMMANDS)+('window',));parser.add_argument('--app');parser.add_argument('--operation',choices=('list','capture','minimize','restore','maximize'),default='list');parser.add_argument('--handle',type=int);parser.add_argument('--pid',type=int);a=parser.parse_args()
    try:
        if a.command=='window':
            windows_only();from safe_windows import approved_action
            if not a.app:parser.error('--app required for window')
            report=approved_action(a,outdir() if a.operation=='capture' else OUTPUT)
        else:report=COMMANDS[a.command]()
        print(json.dumps(report,ensure_ascii=True,indent=2));return 0 if report.get('ok',report.get('ready',False)) else 1
    except Exception as exc:
        print(json.dumps({'ok':False,'error':type(exc).__name__,'message':str(exc)},ensure_ascii=True));return 1
if __name__=='__main__':raise SystemExit(main())
