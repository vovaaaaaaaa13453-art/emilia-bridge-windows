"""One-shot, local-only audio routing. No microphone, open ports or recording files."""
from pathlib import Path
import argparse, json, os, shutil, subprocess, sys, time

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True,help='Exact non-default playback endpoint, as listed by bridge.py audio-devices')
    group=p.add_mutually_exclusive_group(required=True);group.add_argument('--test',action='store_true');group.add_argument('--file',type=Path)
    p.add_argument('--confirm',action='store_true',help='I authorize playback to this output for this run')
    a=p.parse_args()
    if not a.confirm:p.error('Explicit --confirm is required; no audio played')
    if os.name!='nt':p.error('Requires Windows')
    import numpy as np
    import pyaudiowpatch as pyaudio
    from pycaw.pycaw import AudioUtilities, IAudioSessionControl2
    def active():
        ds=[d for d in AudioUtilities.GetAllDevices(data_flow=0,device_state=1) if d.FriendlyName==a.output]
        if len(ds)!=1:raise RuntimeError('Output is not unique')
        e=ds[0].AudioSessionManager.GetSessionEnumerator()
        return [s.QueryInterface(IAudioSessionControl2).GetProcessId() for s in (e.GetSession(i) for i in range(e.GetCount())) if s.GetState()==1]
    result={'ok':False,'output':a.output,'test':a.test,'no_audio_recording_file':True};decode=None
    try:
        if active():raise RuntimeError('Output already busy')
        with pyaudio.PyAudio() as pa:
            was=pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            outputs=[d for d in (pa.get_device_info_by_index(i) for i in range(pa.get_device_count())) if d['hostApi']==was['index'] and d['maxOutputChannels'] and not d['isLoopbackDevice'] and d['name']==a.output]
            if len(outputs)!=1 or outputs[0]['index']==was['defaultOutputDevice']:raise RuntimeError('Select a unique idle, non-default output')
            d=outputs[0];rate=int(d['defaultSampleRate']);ch=int(d['maxOutputChannels']);parts=[];capture=None
            if a.test:
                loop=pa.get_wasapi_loopback_analogue_by_index(d['index']);lc=int(loop['maxInputChannels'])
                if not loop['isLoopbackDevice'] or not loop['name'].startswith(a.output) or int(loop['defaultSampleRate'])!=rate:raise RuntimeError('Loopback mismatch')
                def sample(data,frames,info,status):
                    if len(parts)<200:parts.append(bytes(data))
                    return None,pyaudio.paContinue
                capture=pa.open(format=pyaudio.paFloat32,channels=lc,rate=rate,input=True,input_device_index=loop['index'],frames_per_buffer=512,stream_callback=sample,start=False)
                wave=(np.sin(2*np.pi*997*np.arange(int(rate*.8))/rate)*.02).astype(np.float32)
                synthetic=np.repeat(wave[:,None],ch,axis=1).tobytes()
            else:
                ffmpeg=shutil.which('ffmpeg')
                file=a.file.resolve(strict=True)
                if not ffmpeg or not file.is_file() or file.suffix.lower() not in ('.wav','.mp3','.flac','.m4a','.ogg','.mp4','.mkv'):raise RuntimeError('Local media file and FFmpeg on PATH required')
                decode=subprocess.Popen([ffmpeg,'-nostdin','-v','error','-protocol_whitelist','file,pipe','-i',str(file),'-vn','-sn','-dn','-f','f32le','-ac',str(ch),'-ar',str(rate),'-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                with pa.open(format=pyaudio.paFloat32,channels=ch,rate=rate,output=True,output_device_index=d['index'],frames_per_buffer=512,start=False) as out:
                    if any(pid!=os.getpid() for pid in active()):raise RuntimeError('Output busy')
                    if capture:capture.start_stream()
                    out.start_stream();total=0
                    if a.test:out.write(synthetic);total=len(synthetic)
                    else:
                        last=time.monotonic()
                        while True:
                            data=decode.stdout.read(8192*ch*4)
                            if not data:break
                            out.write(data);total+=len(data)
                            if time.monotonic()-last>=1:
                                if any(pid!=os.getpid() for pid in active()):raise RuntimeError('Output busy')
                                last=time.monotonic()
                    session=active();result['route_verified']=set(session)=={os.getpid()}
                    if capture:capture.stop_stream()
                    out.stop_stream()
                if decode and decode.wait(timeout=5)!=0:raise RuntimeError('Decode failed')
                if a.test:
                    v=np.frombuffer(b''.join(parts),dtype=np.float32).reshape(-1,lc).mean(axis=1)
                    if len(v)<rate*.1:raise RuntimeError('No samples')
                    spec=np.abs(np.fft.rfft(v*np.hanning(len(v))));freq=np.fft.rfftfreq(len(v),1/rate);peak=float(freq[1+np.argmax(spec[1:])]);ratio=float(spec[(freq>985)&(freq<1009)].sum()/(spec.sum()+1e-12))
                    result.update(peak_hz=round(peak,1),tone_hz=997,ok=result['route_verified'] and abs(peak-997)<8 and ratio>.4)
                else:result['ok']=result['route_verified'] and total>0
            finally:
                if capture:capture.close()
    except Exception as exc:result.update(error_type=type(exc).__name__)
    finally:
        if decode and decode.poll() is None:decode.terminate();decode.wait(timeout=3)
    print(json.dumps(result,ensure_ascii=True));return 0 if result['ok'] else 1
if __name__=='__main__':raise SystemExit(main())
