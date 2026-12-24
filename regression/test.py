"""Run trusted local lab sketches only. No download or flash."""
from pathlib import Path
import argparse,os,shutil,hashlib,json,subprocess,sys
root=Path(__file__).resolve().parent
out=root/'out'
cc=os.environ.get('CXX') or shutil.which('g++') or r'C:\Program Files\CodeBlocks\MinGW\bin\g++.exe'
env=dict(os.environ,PATH=str(Path(cc).parent)+os.pathsep+os.environ['PATH'])
# Independent test fixture. These expectations are never read from the sketch.
expected={'idle':[], 'press':[(135,1),(995,0),(4310,1)], 'wrap':[(505,1),(1015,0)]}
def verify(trace,case,scenario):
    lines=[s.split() for s in trace.splitlines()]
    def events(tag):
        return [(int(t),*a) for t,k,*a in lines if k==tag]
    errors=[]
    if events('UART')!=[(0,'115200','4','2','1')]:errors.append('UART_CONFIG')
    modes=events('MODE')
    if any(pin in ('1','2') for t,pin,mode in modes):errors.append('UART_PIN_REUSED')
    if (0,'4','3') not in modes:errors.append('LED_PIN')
    if case!='base' and (0,'5','2') not in modes:errors.append('BUTTON_PIN')
    sends=events('SEND')
    times=[t for t,*_ in sends]
    if not times:errors.append('PING_MISSING')
    elif times!=list(range(0,21000,1000)):errors.append('PING_SCHEDULE')
    if any(payload!=['PING'] for _,*payload in sends):errors.append('PING_PAYLOAD')
    led=[(t,int(v)) for t,pin,v in events('WRITE') if pin=='4']
    want=[(0,0)]+([] if case=='base' else expected[scenario])
    if led!=want:errors.append('LED_TRACE')
    return dict(errors=errors,ping_ms=times,led_ms_level=led,expected_led=want)

def evaluate(case, host_only=False):
    d=out/case
    d.mkdir(parents=True,exist_ok=True)
    src=(root/'cases'/case/(case+'.ino')).read_bytes()
    (d/'sketch.ino').write_bytes(src)
    exe=d/'host.exe'
    subprocess.run([cc,'-std=c++11','-Wall','-Wextra','-static','-I',str(d),str(root/'host.cpp'),'-o',str(exe)],check=True,env=env,timeout=45)
    traces={}
    for i,scenario in enumerate(expected):
        trace=subprocess.check_output([str(exe),str(i)],text=True,timeout=4)
        (d/(scenario+'.txt')).write_text(trace)
        traces[scenario]=verify(trace,case,scenario)
    digest=hashlib.sha256(src).hexdigest()
    stamp=d/'build.json'
    info=json.loads(stamp.read_text()) if not host_only and stamp.exists() else {}
    image=d/(case+'.ino.bin')
    built=(info.get('source')==digest and image.exists() and
           hashlib.sha256(image.read_bytes()).hexdigest()==info.get('binary') and info.get('board')=='esp32:esp32:XIAO_ESP32S3')
    errors=sorted({e for t in traces.values() for e in t['errors']})
    return dict(target_build='PASS' if built else 'UNKNOWN',source=digest,
                decision='BLOCK' if errors else 'PASS' if built else 'REVIEW',
                errors=errors,hardware='UNKNOWN',traces=traces)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-only',action='store_true',
                        help='Check host traces without requiring ESP32 build artifacts.')
    args=parser.parse_args()
    results={}
    for case in ['base','A','B','C','D','E']:
        r=results[case]=evaluate(case,args.host_only)
        print(case,r['target_build'],r['decision'],r['errors'],len(r['traces']['press']['ping_ms']),r['traces']['press']['led_ms_level'],flush=True)
    (root/'results.json').write_text(json.dumps(results,indent=2))
    # Check the detector against labels only after deriving each verdict from traces.
    labels={'base':[],'A':[],'B':['BUTTON_PIN','LED_TRACE','UART_PIN_REUSED'],
            'C':['PING_MISSING'],'D':['PING_SCHEDULE'],'E':['LED_TRACE']}
    for case,r in results.items():
        if r['errors']!=labels[case]:sys.exit('Unexpected outcome: '+case)
        for scene,trace in r['traces'].items():
            want=set(labels[case])
            if scene=='idle':
                want.discard('LED_TRACE')
            if set(trace['errors'])!=want:
                sys.exit(f"Unexpected errors: {case}/{scene}: {trace['errors']}")
    if not args.host_only and any(r['target_build']!='PASS' for r in results.values()):sys.exit(2)
