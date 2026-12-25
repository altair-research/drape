"""스토어 스크린샷 4장(+시안 1장)을 실제 앱에서 만든다.

- 앱을 임시 폴더에 복사하고, 화면마다 '상태를 미리 세팅하는 스크립트'를 끼워 넣은 html 을 만든다.
- headless Chrome 으로 540x960 CSS 뷰포트 x2 배율 = 1080x1920 (Play 요구 9:16) 로 캡처한다.
- 카메라 대신 일러스트 인물(model.png)을 쓴다.
"""
import os, re, shutil, subprocess, threading, http.server, socketserver, functools, time

SRC = r"C:\dev\drape"
TMP = r"C:\Users\altai\AppData\Local\Temp\cm-shots"
OUT = r"C:\dev\drape\store\screenshots"
LANG = "en"   # --lang=ko 면 store/screenshots/ko/ 에 한국어판 (11-17 서연: 한국 사용자에게 영어 한 벌은 "한국어 돼?"를 남김)
CHROME = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
PORT = 8791

LIKED = '["#FF7F6E","#FFB088","#FF8FA3","#E7A0B8"]'   # 코랄·피치·살몬핑크·로즈핑크

SHOTS = [
    # (파일명, intro 표시, 담은 색, 추가 동작)
    ("01-main",    "1", "[]",    "chips[4].click();"),                       # 코랄을 얼굴 아래 댄 기본 화면
    # 12-25 서연: 1·3·4번이 같은 코랄 그림으로 보임 → 4번(3단계)은 여름 로즈 핑크, 3번(♥ 비교)은 피치가 먼저
    ("02-levels",  "1", "[]",    "chips[19].click(); q('levels').classList.add('show'); hideHint();"),
    ("03-liked",   "1", '["#FFB088","#FF7F6E","#FF8FA3","#E7A0B8"]',   "q('heartTab').click(); hideHint();"),      # 좋아요한 색끼리 비교
    ("04-intro",   "",  "[]",    "chips[4].click();"),                       # 처음 안내 팝업
    # 10-28 시안: 결과 화면(좋아요 목록의 계절 분포 + 결과 공유 버튼). MARKET §5-4 "비교가 우리의 결과 화면"
    # 12-24: 결과 화면은 글씨가 작아 스토어 썸네일에서 안 읽혀 1.5배로 찍는다(= 360 폭 폰과 같은 배치). 캡처에만, 앱은 그대로
    ("05-result",  "1", LIKED[:-1] + ',"#A8C8E8","#FF7F6E@2"]', "document.documentElement.style.zoom='1.5'; q('openSaved').click(); hideHint(); setTimeout(function(){ if(document.activeElement) document.activeElement.blur(); }, 200);"),
]

HEAD = """<script>
try{
  localStorage.setItem('drape.lang','%s');
  %s
  localStorage.setItem('drape.saved','%s');
}catch(e){}
try{ navigator.mediaDevices.getUserMedia = undefined; }catch(e){}
</script>
"""

TAIL = """<script>
(function(){
  var q=function(id){return document.getElementById(id);};
  var chips=document.querySelectorAll('#strip .chip');
  var hideHint=function(){ q('hint').classList.add('off'); };
  q('stage').classList.remove('blocked');
  q('shot').src='model.png';
  q('stage').classList.add('photo');
  %s
})();
</script>
"""

def build():
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP)
    for f in ("index.html", "manifest.json", "icon-192.png", "icon-512.png",
              "icon-maskable-512.png", "apple-touch-icon.png"):
        shutil.copy(os.path.join(SRC, f), TMP)
    shutil.copy(os.path.join(r"C:\dev\drape\store\screenshots", "model.png"), TMP)

    base = open(os.path.join(TMP, "index.html"), encoding="utf-8").read()
    # 서비스워커는 캡처에 방해만 되므로 뺀다
    base = base.replace('navigator.serviceWorker.register("sw.js")', 'Promise.resolve()')

    for name, intro, saved, extra in SHOTS:
        intro_line = "localStorage.setItem('drape.intro','1');" if intro else "localStorage.removeItem('drape.intro');"
        html = base.replace("</head>", HEAD % (LANG, intro_line, saved) + "</head>", 1)
        html = html.replace("</body>", TAIL % extra + "</body>", 1)
        open(os.path.join(TMP, name + ".html"), "w", encoding="utf-8", newline="\n").write(html)
    print("built", len(SHOTS), "pages in", TMP)

def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=TMP)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def shoot():
    os.makedirs(OUT, exist_ok=True)
    for name, *_ in SHOTS:
        dst = os.path.join(OUT, name + ".png")
        if os.path.exists(dst):
            os.remove(dst)
        cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
               "--window-size=540,960", "--force-device-scale-factor=2",
               "--virtual-time-budget=9000", "--screenshot=" + dst,
               f"http://127.0.0.1:{PORT}/{name}.html"]
        subprocess.run(cmd, capture_output=True, timeout=180)
        size = os.path.getsize(dst) if os.path.exists(dst) else 0
        print(f"  {name}.png  {size/1024:.0f}KB")

if __name__ == "__main__":
    import sys
    for a in [a for a in sys.argv[1:] if a.startswith("--lang=")]:
        LANG = a.split("=", 1)[1]; sys.argv.remove(a)
        if LANG != "en": OUT = os.path.join(OUT, LANG)
    if len(sys.argv) > 1:   # 이름을 주면 그 장만 (예: python make-screenshots.py 05-result)
        SHOTS[:] = [s for s in SHOTS if s[0] in sys.argv[1:]]
    build()
    httpd = serve()
    time.sleep(1)
    shoot()
    httpd.shutdown()
    from PIL import Image
    for name, *_ in SHOTS:
        p = os.path.join(OUT, name + ".png")
        if os.path.exists(p):
            print(name, Image.open(p).size)
