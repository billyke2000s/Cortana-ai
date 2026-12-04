"""One-file entry point: local assistant, speech, browser and phone QR."""
import sys,os,threading,queue,time,json,webbrowser,traceback
from pathlib import Path
from runtime import Runtime,DATA,qr_matrix
from server import AppServer
def crash_logging():
    """The windowed exe has no console, so a crash left no trace. Python errors in any thread and native crashes
    (faulthandler) now go to DATA/crash.log, newest at the end."""
    import faulthandler
    DATA.mkdir(parents=True,exist_ok=True)
    log=open(DATA/'crash.log','a',encoding='utf8',buffering=1)
    log.write(f"--- Cortana started {time.strftime('%Y-%m-%d %H:%M:%S')} (pid {os.getpid()})\n")
    faulthandler.enable(log,all_threads=True)
    def write(kind,exc_type,exc,tb):
        log.write(f"{time.strftime('%H:%M:%S')} {kind}:\n"+''.join(traceback.format_exception(exc_type,exc,tb))+'\n')
    sys.excepthook=lambda t,e,tb:write('unhandled error',t,e,tb)
    threading.excepthook=lambda a:write(f'error in thread {a.thread.name if a.thread else "?"}',a.exc_type,a.exc_value,a.exc_traceback)
    return log,write

def clean_old_unpacks():
    """Each run of the one-file exe unpacks into %TEMP%\\_MEIxxxx and deletes it on exit; if a helper still held a file,
    Windows refused ('Failed to remove temporary directory') and the copy stayed behind. Remove earlier Cortana copies
    (identified by Cortana's own files) so they don't pile up. Other apps' _MEI folders are never touched."""
    import shutil,tempfile
    mine=getattr(sys,'_MEIPASS',None)
    if not mine:return
    for d in Path(tempfile.gettempdir()).glob('_MEI*'):
        try:
            if str(d)!=mine and (d/'voice-profile'/'voice_profile.json').exists() and (d/'assets'/'cortana.glb').exists() and time.time()-d.stat().st_mtime>600:
                shutil.rmtree(d,ignore_errors=True)
        except OSError:pass

def open_desktop(url):
    """Open the full local UI in a dedicated Chromium app window, not a browser tab."""
    import shutil, subprocess
    if os.name == 'nt':
        candidates = [shutil.which('msedge'), shutil.which('chrome')]
        for base in (os.environ.get('PROGRAMFILES(X86)'), os.environ.get('PROGRAMFILES'), os.environ.get('LOCALAPPDATA')):
            if base:
                candidates.extend(str(Path(base)/p) for p in ('Microsoft/Edge/Application/msedge.exe', 'Google/Chrome/Application/chrome.exe'))
        for browser in candidates:
            if browser and Path(browser).is_file():
                try:
                    subprocess.Popen([browser, '--app='+url, '--window-size=1280,850'])
                    return
                except OSError:
                    continue
    webbrowser.open(url)

def start_services(runtime, no_tunnel):
    """Start each optional service without depending on the others' readiness."""
    failures = {
        'model': 'The local model could not start. Check Ollama and restart Cortana.',
        'microphone': 'Speech recognition could not start. You can still type a message.',
        'phone': 'Phone pairing could not start. Check your connection and restart Cortana.',
    }

    def start(name, initialise):
        if runtime.closing.is_set():
            return
        try:
            initialise()
        except Exception:
            if runtime.closing.is_set():
                return
            detail = traceback.format_exc()
            message = failures.get(name, 'Could not prepare ' + name + '.')
            runtime.startup_errors[name] = message
            if name == 'model':
                runtime.error = message
            runtime.report(message)
            with (DATA / 'startup-error.log').open('a', encoding='utf8') as log:
                log.write(name + ':\n' + detail + '\n')

    services = {
        'voice': runtime.voice.prepare,
        'lip sync': lambda: runtime.lips.prepare(runtime.update),
        'model': runtime.ensure_ai,
        'microphone': runtime.ensure_stt,
    }
    if not no_tunnel:
        services['phone'] = runtime.start_tunnel
    else:
        runtime.startup_errors['phone'] = 'Phone pairing is disabled for this run.'
    workers = [threading.Thread(target=start, args=(name, initialise),
                               name='setup-' + name, daemon=True)
               for name, initialise in services.items()]
    for worker in workers:
        worker.start()
    return workers


def main():
    import argparse
    if sys.stdout is None:sys.stdout=open(os.devnull,'w')   # the windowed exe has no console; --headless prints status lines
    if sys.stderr is None:sys.stderr=open(os.devnull,'w')
    crash_log,log_error=crash_logging()
    threading.Thread(target=clean_old_unpacks,daemon=True).start()
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=0);parser.add_argument('--headless',action='store_true');parser.add_argument('--no-tunnel',action='store_true');parser.add_argument('--no-open',action='store_true');args=parser.parse_args()
    events=queue.Queue();runtime=Runtime(events.put)
    runtime.ask_model=not args.headless   # first launch: let the user pick the model (headless/tests keep the automatic pick)
    # Tailscale needs the same local port every launch so the phone address keeps working.
    port=args.port or (int(runtime.store.get('port',47817)) if runtime.store.get('phone_access','cloudflare')=='tailscale' else 0)
    server=AppServer(('127.0.0.1',port),runtime)
    runtime.local_url=f'http://127.0.0.1:{server.server_address[1]}'
    threading.Thread(target=server.serve_forever,daemon=True).start()
    (DATA/'launch-state.json').write_text(json.dumps({'url':runtime.local_url,'pid':os.getpid()}))
    start_services(runtime, args.no_tunnel)
    threading.Thread(target=runtime.background_loop,daemon=True).start()   # calendar reminders
    if args.headless and not args.no_open:open_desktop(runtime.local_url)
    if args.headless:
        print('CORTANA_LOCAL_URL='+runtime.local_url,flush=True)
        try:
            while True:
                try:print(events.get(timeout=1),flush=True)
                except queue.Empty:pass
        except KeyboardInterrupt:pass
        finally:runtime.close();server.shutdown();server.server_close()
        return
    import tkinter as tk
    import webview
    # WebView2 runs its own GUI loop on the main thread. Tk is only used for
    # the independent control indicator, never as the main desktop UI.
    closed=threading.Event()
    web=webview.create_window('Cortana',runtime.local_url,width=1280,height=850,min_size=(800,600),background_color='#041228')
    web.events.closed += lambda: closed.set()
    def verify_desktop():
        # CI and diagnostics: confirm the real holographic page loaded in the embedded window.
        try:
            if web.evaluate_js("Boolean(document.querySelector('#cortana-sprite') && document.querySelector('#mic') && document.querySelector('#nav'))"):
                (DATA/'desktop-ready.json').write_text(json.dumps({'renderer':'edgechromium','url':runtime.local_url}))
        except Exception as e:
            log_error('desktop page verification',type(e),e,e.__traceback__)
    web.events.loaded += verify_desktop
    def overlay_loop():
        window=tk.Tk();window.withdraw()
        window.report_callback_exception=lambda t,e,tb:log_error('control overlay',t,e,tb)
        overlay=None
        def show_overlay():
            """Glowing blue frame round the whole screen while she has control. Click-through, always on top, and hidden from
            screenshots (her own included), so it never gets in her way or yours."""
            o=tk.Toplevel(window);o.overrideredirect(True);o.attributes('-topmost',True)
            sw,sh=o.winfo_screenwidth(),o.winfo_screenheight();o.geometry(f'{sw}x{sh}+0+0')
            key='#010203';o.configure(bg=key)
            try:o.attributes('-transparentcolor',key)
            except tk.TclError:pass
            c=tk.Canvas(o,width=sw,height=sh,bg=key,highlightthickness=0);c.pack()
            frames=[c.create_rectangle(w/2+i,w/2+i,sw-w/2-i,sh-w/2-i,outline=col,width=w) for i,(w,col) in enumerate([(16,'#0b3a73'),(9,'#1c78d8'),(3,'#9fe2ff')])]
            c.create_rectangle(sw/2-300,10,sw/2+300,44,fill='#06213f',outline='#5cc8ff',width=2)
            c.create_text(sw/2,27,text='◆  CORTANA HAS CONTROL  ·  press ESC to stop',fill='#bfeeff',font=('Segoe UI',12,'bold'))
            o.update_idletasks()
            try:
                import ctypes
                u=ctypes.windll.user32;hwnd=u.GetParent(o.winfo_id()) or o.winfo_id()
                u.SetWindowLongW(hwnd,-20,u.GetWindowLongW(hwnd,-20)|0x80000|0x20|0x80|0x08000000)   # layered, click-through, no taskbar, no focus
                u.SetWindowDisplayAffinity(hwnd,0x11)   # WDA_EXCLUDEFROMCAPTURE (Windows 10 2004+): not in screenshots
            except Exception:pass
            phase=[0]
            def pulse():
                if not o.winfo_exists():return
                phase[0]=(phase[0]+1)%20;glow=['#1c78d8','#2a8cf0','#3aa2ff','#2a8cf0'][phase[0]//5]
                c.itemconfigure(frames[1],outline=glow);o.after(120,pulse)
            pulse();return o
        try:
            import control;control.restore_cursor()   # if a previous run crashed mid-task, give the user their own cursor back
        except Exception:pass
        def poll():
            nonlocal overlay
            if runtime.control_visible and overlay is None:
                try:overlay=show_overlay()
                except Exception as e:log_error('could not draw the control border',type(e),e,e.__traceback__);runtime.control_visible=False
            elif not runtime.control_visible and overlay is not None:
                overlay.destroy();overlay=None
            try:
                while True:events.get_nowait()
            except queue.Empty:pass
            if closed.is_set():window.destroy();return
            window.after(100,poll)
        poll();window.mainloop()
    indicator=threading.Thread(target=overlay_loop,daemon=True)
    indicator.start()
    try:
        webview.start(gui='edgechromium',debug=False)
    finally:
        closed.set()
        runtime.close()
        server.shutdown();server.server_close()
        indicator.join(timeout=2)
        try:
            import control;control.restore_cursor()
        except Exception:pass
if __name__=='__main__':
    try:main()
    except Exception:
        DATA.mkdir(parents=True,exist_ok=True);(DATA/'startup-error.log').write_text(traceback.format_exc(),encoding='utf8')
        try:
            from tkinter import messagebox
            messagebox.showerror('Cortana could not start','See startup-error.log in '+str(DATA))
        except Exception:pass
