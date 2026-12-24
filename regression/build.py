from pathlib import Path
from hashlib import sha256
import json, subprocess
root=Path(__file__).resolve().parent
out=root/'out'
out.mkdir(exist_ok=True)
target='esp32:esp32:XIAO_ESP32S3'
for src in sorted((root/'cases').glob('*/*.ino')):
    name=src.stem
    dest=out/name
    dest.mkdir(exist_ok=True)
    stamp=dest/'build.json'
    stamp.unlink(missing_ok=True)
    digest=sha256(src.read_bytes()).hexdigest()
    cmd=['arduino-cli','compile','--jobs','3','--fqbn',target,'--output-dir',str(dest),str(src.parent)]
    with (dest/'build.log').open('wb') as log:
        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    image=(dest/(name+'.ino.bin')).read_bytes()
    if not image or digest!=sha256(src.read_bytes()).hexdigest(): raise RuntimeError(name)
    stamp.write_text(json.dumps(dict(board=target,source=digest,binary=sha256(image).hexdigest(),size=len(image)),indent=2))
    print(name,len(image),flush=True)
