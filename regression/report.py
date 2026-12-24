from pathlib import Path
import json
root=Path(__file__).resolve().parent
data=json.loads((root/'results.json').read_text())
labels=['原程序','正常增加按键','按键占用 TX','删除发送','周期改为 10 秒','阻塞式等待']
html="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MakerPilot | 串口与按键回归实验</title>
<style>
body{background:#f4f6f8;color:#182940;font:16px/1.6 system-ui,'Microsoft YaHei';margin:0}main{margin:34px auto;max-width:1040px;padding:0 16px}small{color:#476579}h1{font-size:clamp(22px,4vw,32px);margin:5px 0}article{background:white;padding:16px 22px;margin:14px 0;border-radius:12px;border:1px solid #dbe3ea}header{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px}strong{font-size:18px}b{color:#007260}b.BLOCK{color:#bf4324}svg{width:100%;display:block}a{color:#1459ac}summary{cursor:pointer}p{margin:6px 0}code{word-break:break-all}footer{font-size:14px;color:#46617a}.scroll{overflow:auto}svg{min-width:560px}
</style><main><small>MakerPilot　/　ESP32-S3　·　离线实验 01</small>
<h1>加一个按键，原有串口还能按时发送吗？</h1>
<p>上排蓝点为 21 秒内的 PING，下排绿线为前 5 秒的 LED 电平，灰色虚线标出预期翻转时刻。两排时间尺度不同。</p>
<small>每份源码均编译到 XIAO ESP32-S3，并另用主机模拟 Arduino 接口。没有烧录或测量实物。点击各版本标题查看源码。</small>"""
for (case,r),label in zip(data.items(),labels):
 t=r['traces']['press']
 led=t['led_ms_level']
 points='M110 93'
 for ms,v in led:
    if ms<5000:points+=f' H{110+ms*.15} V{70 if v else 93}'
 dots=''.join(f'<circle cx="{110+ms/28}" cy="27" r="5" fill="#2164c3"/>' for ms in t['ping_ms'])
 lines=''.join(f'<path d="M{110+ms*.15} 62v39" stroke="#8a9db0" stroke-dasharray="3 3"/>' for ms,v in t['expected_led'][1:])
 desc='　'.join(r['errors']) or '本组检查通过'
 summary='、'.join(str(ms) for ms,v in led[1:]) or '无'
 html+=f"""<article><header><strong><a href="cases/{case}/{case}.ino">{case} · {label}</a></strong><b class="{r['decision']}">编译 {r['target_build']}　/　{r['decision']}</b></header>
 <div class="scroll"><svg viewBox="0 0 960 114" font-family="system-ui" font-size="15" fill="#415574">
 <text x="0" y="32">PING</text><text x="0" y="87">LED</text><path d="M110 27H860M110 93H860" stroke="#cdd9e4"/>{dots}{lines}
 <path d="{points} H860" fill="none" stroke="#008273" stroke-width="3"/>
 <text x="880" y="32">21 秒</text><text x="880" y="87">5 秒</text></svg></div>
 <p>发包 {len(t['ping_ms'])} 次　·　LED 翻转时刻（ms） {summary}</p><small>{desc}</small>
 <details><summary>查看三组输入的事件记录</summary>"""
 for scene,title in [('idle','无按键'),('press','抖动、长按、干扰脉冲'),('wrap','计时器跨越 32 位回绕')]:
    html+=f'<p><a href="out/{case}/{scene}.txt">{title}</a>　'+(', '.join(r['traces'][scene]['errors']) or '通过')+'</p>'
 html+='</details></article>'
html+='<footer>PASS 仅限当前样例。BLOCK 表示出现回归。<a href="results.json">完整 JSON</a> · <a href="README.md">实验说明</a></footer></main></html>'
(root/'report.html').write_text(html,encoding='utf8')
