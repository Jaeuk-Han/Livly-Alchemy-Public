"""The repository's hero image, composed in the workshop's own colours from screens of the deployed tutorial.

  python tools/make_hero.py          -> report/submission_kit/images/hero.png (1600 x 800)"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
K = ROOT / "report" / "submission_kit" / "images"
u = lambda p: (ROOT / p).resolve().as_uri()
FRUITS = ["snow_crystal", "wreath_ribbon", "white_bellflower", "star_ornament", "dry_twig", "seashell", "pearl", "red_mushroom"]
HTML = f"""<!doctype html><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}} body{{width:1600px;height:800px;overflow:hidden;font-family:"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif;
  background:radial-gradient(1200px 700px at 72% 40%, #9a1a14 0%, #7a0b0b 45%, #4c0505 100%);color:#fff5dc;position:relative}}
body:before{{content:"";position:absolute;inset:22px;border:2px solid #e3c16088;border-radius:26px}}
body:after{{content:"";position:absolute;inset:30px;border:1px solid #e3c16044;border-radius:20px}}
.l{{position:absolute;left:70px;top:112px;width:640px;text-align:center}}
.tag{{display:inline-block;padding:7px 16px;border-radius:999px;background:#1f6b47;color:#f5dc92;font-weight:700;font-size:19px;letter-spacing:.5px;border:1px solid #e3c16099}}
.band{{margin:24px auto 16px;width:520px;display:block;filter:drop-shadow(0 8px 18px #0006)}}
h1{{font-size:62px;line-height:1.12;font-weight:800;color:#fbf0cf;letter-spacing:-1px;text-shadow:0 3px 0 #3a0404}}
h1 b{{color:#f1cf6e}}
p{{margin-top:22px;font-size:25px;line-height:1.55;color:#f3e3c2}}
.fr{{margin-top:30px;display:flex;gap:12px;justify-content:center}}
.fr i{{width:64px;height:64px;border-radius:16px;background:#fbf5e6;border:2px solid #e3c160;display:grid;place-items:center;box-shadow:0 5px 0 #3a0404}}
.fr img{{width:50px;height:50px;object-fit:contain}}
.fr span{{align-self:center;font-size:30px;color:#f1cf6e;font-weight:800;margin:0 2px}}
.url{{position:absolute;left:70px;width:640px;text-align:center;bottom:64px;font-size:22px;color:#f1cf6e;font-weight:700;letter-spacing:.3px}}
.ph{{position:absolute;width:300px;height:650px;border-radius:34px;overflow:hidden;border:5px solid #f5e6b8;box-shadow:0 26px 50px #0009, 0 0 0 2px #8a6a2c}}
.ph img{{width:100%;height:100%;object-fit:cover;display:block}}
.a{{left:800px;top:120px;transform:rotate(-7deg)}} .b{{left:1040px;top:66px;transform:rotate(1.5deg);z-index:2}} .c{{left:1272px;top:128px;transform:rotate(8deg)}}
.sp{{position:absolute;color:#f1cf6e;font-size:30px;opacity:.85}}
</style>
<div class="l"><span class="tag">가천대학교 × ENSAPIA 해커톤</span>
<img class="band" src="{u('app/ui/title_mixterin.png')}">
<h1>열매 두 개로 빚는<br><b>하나뿐인 리블리</b></h1>
<p>AI가 열매를 장식으로 그리고 자리를 고릅니다.<br>하나씩 고르고, 바꾸고, 되돌릴 수 있습니다.</p>
<div class="fr">{''.join(f'<i><img src="{u(f"assets/island/fruit_{f}.png")}"></i>' + ('<span>+</span>' if n == 0 else '') for n, f in enumerate(FRUITS[:5]))}</div></div>
<div class="ph a"><img src="{(K / 'tutorial_01.png').as_uri()}"></div>
<div class="ph c"><img src="{(K / 'tutorial_08.png').as_uri()}"></div>
<div class="ph b"><img src="{(K / 'tutorial_cutscene_final.png').as_uri()}"></div>
<span class="sp" style="left:770px;top:70px">✦</span><span class="sp" style="left:1545px;top:92px;font-size:22px">✦</span><span class="sp" style="left:752px;top:700px;font-size:20px">✦</span>"""
tmp = ROOT / "out" / "hero.html"; tmp.parent.mkdir(exist_ok=True); tmp.write_text(HTML, encoding="utf-8")
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True); pg = b.new_page(viewport={"width": 1600, "height": 800}, device_scale_factor=1)
    pg.goto(tmp.as_uri()); pg.wait_for_timeout(600); pg.screenshot(path=str(K / "hero.png")); b.close()
print(K / "hero.png")
