"""Diagrams for the submission kit, drawn as SVG from the lists below and rendered to PNG in a browser.

  python tools/kit_diagrams.py          -> report/submission_kit/diagrams/*.svg, *.png"""
import html
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path("report/submission_kit/diagrams"); OUT.mkdir(parents=True, exist_ok=True)
INK, LINE, GOLD, GREEN, RED, PAPER, CARD = "#3a2a12", "#8a6a2c", "#e3c160", "#1f6b47", "#7a0b0b", "#fbf5e6", "#fffaf0"
FONT = "font-family='Malgun Gothic, Pretendard, sans-serif'"
esc = html.escape


def text(x, y, s, size=15, weight=400, fill=INK, anchor="middle"):
    lines = s.split("\n")
    return "".join(f"<text x='{x}' y='{y + i * size * 1.35:.1f}' font-size='{size}' font-weight='{weight}' fill='{fill}' text-anchor='{anchor}' {FONT}>{esc(l)}</text>" for i, l in enumerate(lines))


def box(x, y, w, h, title, body="", fill=CARD, stroke=LINE, head=None):
    out = f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='10' fill='{fill}' stroke='{stroke}' stroke-width='1.6'/>"
    if head:
        out += f"<path d='M{x},{y + 34} v-24 a10,10 0 0 1 10,-10 h{w - 20} a10,10 0 0 1 10,10 v24 z' fill='{head}'/>" + text(x + w / 2, y + 23, title, 15, 700, "#fff9ea")
        out += text(x + 12, y + 56, body, 13, 400, INK, "start")
    else:
        out += text(x + w / 2, y + (h / 2 + 5 if not body else 26), title, 15, 700) + (text(x + w / 2, y + 48, body, 12.5) if body else "")
    return out


def arrow(x1, y1, x2, y2, label="", dash=False, color=LINE, lx=None, ly=None):
    dashed = "stroke-dasharray='6 4'" if dash else ""
    d = f"<line x1='{x1}' y1='{y1}' x2='{x2}' y2='{y2}' stroke='{color}' stroke-width='1.8' marker-end='url(#a)' {dashed}/>"
    if label:
        d += text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 7, label, 12.5, 400, INK)
    return d


def svg(name, w, h, title, body):
    head = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'><defs><marker id='a' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='8' markerHeight='8' orient='auto-start-reverse'>"
            f"<path d='M0,0 L10,5 L0,10 z' fill='{LINE}'/></marker></defs><rect width='{w}' height='{h}' fill='{PAPER}'/>" + text(28, 40, title, 22, 700, RED, "start"))
    (OUT / f"{name}.svg").write_text(head + body + "</svg>", encoding="utf-8")


def sequence(name, title, actors, steps, w=1500):
    """steps: (from, to, label) | ('note', actor index, text) | ('band', text)"""
    n, top, gap = len(actors), 80, 46; xs = [110 + i * (w - 220) / (n - 1) for i in range(n)]
    h = top + 60 + gap * len(steps) + 40; b = ""
    for x, a in zip(xs, actors):
        b += box(x - 90, top, 180, 44, a, fill=GREEN if a == actors[0] else CARD) if False else box(x - 90, top, 180, 44, a)
        b += f"<line x1='{x}' y1='{top + 44}' x2='{x}' y2='{h - 24}' stroke='{LINE}' stroke-width='1.2' stroke-dasharray='4 5'/>"
    y = top + 44 + gap
    for s in steps:
        if s[0] == "band":
            b += f"<rect x='24' y='{y - 22}' width='{w - 48}' height='28' rx='6' fill='{GOLD}' opacity='.45'/>" + text(40, y - 3, s[1], 13.5, 700, INK, "start")
        elif s[0] == "note":
            x = xs[s[1]]; tw = max(len(l) for l in s[2].split("\n")) * 12.5 + 24
            b += f"<rect x='{x - tw / 2}' y='{y - 20}' width='{tw}' height='28' rx='6' fill='#fff' stroke='{GOLD}'/>" + text(x, y - 1, s[2], 12.5)
        else:
            a, c, label = s[:3]; dash = len(s) > 3
            if a == c:
                x = xs[a]; b += f"<path d='M{x},{y - 12} h46 v16 h-40' fill='none' stroke='{LINE}' stroke-width='1.8' marker-end='url(#a)'/>" + text(x + 56, y + 1, label, 12.5, 400, INK, "start")
            else:
                b += arrow(xs[a] + (6 if c > a else -6), y, xs[c] - (6 if c > a else -6), y, label, dash)
        y += gap
    svg(name, w, h, title, b)


# 1. system
b = box(40, 80, 560, 470, "브라우저 · app/workshop.html (모바일 화면)", head=GREEN, body="")
for i, (t, d) in enumerate([("섬 화면", "수확 · 인벤토리 · 리블리 변경"), ("연금 공방 (게임 뷰)", "부위 선택 · 주 열매/덧열매\n붓 · 통째로 고르기"), ("편집 엔진", "부위별 레이어 + 편집 기록 합성\n조각 기록 · 영역 밖 0 검사\n되돌리기"),
                          ("리그 재생기", "뼈대에 부위 그림을 붙여 걷기/대기"), ("믹스테린 컷씬 (app/duet)", "서버를 기다리는 동안 반복 재생\n4조각 음악"), ("따라 하기 튜토리얼", "화면 상태를 읽어 다음 누를 곳 표시")]):
    b += box(64 + (i % 2) * 262, 132 + (i // 2) * 136, 250, 120, t, d)
b += box(700, 80, 520, 470, "파이썬 서버 · alchemy/ (표준 라이브러리 HTTP)", head=RED)
for i, (t, d) in enumerate([("server.py", "REST API\n편집 기록 검증 · 저장"), ("kits.py", "열매 조각 묶음 생성\n누끼 · 자르기"), ("apply.py / rig.py", "부위에 입히기\n뼈대 결합 · 그림자"),
                          ("wallet.py", "열매 지갑\n요청 id로 한 번만 차감"), ("imageapi.py", "이미지 API 호출\n미지원 인자 제외"), ("materials.json · archetypes/", "재료 속성 · 체형과 부위 데이터")]):
    b += box(720 + (i % 2) * 245, 132 + (i // 2) * 136, 235, 120, t, d)
b += box(1320, 110, 240, 110, "OpenAI Image API", "조각 묶음 그리기\n놓을 자리 제안", fill="#fff", stroke=GREEN)
b += box(1320, 290, 240, 110, "저장소", "로컬: data/ 폴더\nVercel: Redis 미러", fill="#fff", stroke=GREEN)
b += box(1320, 440, 240, 110, "에셋", "종별 기본 부위 · 공용 키트\n섬 · 아바타 · 컷씬 그림", fill="#fff", stroke=GREEN)
b += arrow(600, 250, 700, 250, "JSON / PNG", lx=650) + arrow(700, 330, 600, 330, "", True) + arrow(1220, 165, 1320, 165) + arrow(1220, 345, 1320, 345) + arrow(1320, 495, 1220, 495, "", True)
svg("01_system", 1600, 590, "1. 시스템 구성", b)

# 2. mixing sequence
sequence("02_mix_sequence", "2. 조합하기 한 번의 흐름 (주 열매 + 덧열매)", ["집사", "연금 공방 (브라우저)", "서버", "이미지 API", "저장소"], [
    (0, 1, "부위 · 주 열매 · 덧열매 고르고 [조합하기]"), (1, 1, "컷씬 시작, 젓기 구간 반복"), (1, 2, "POST slots/{부위}  (요청 id)"),
    ("band", "주 열매: 부위를 통째로 새로 입힘"), (2, 4, "공용 키트가 있으면 그대로 사용"), (2, 3, "없으면 조각 묶음 그리기 (배치 가이드 + 재료 속성)"), (3, 2, "조각 시트", True),
    (2, 2, "누끼 · 조각/마스크로 자르기 · 뼈대 결합"), (2, 4, "개체 저장 + 열매 차감 (요청 id당 한 번)"), (2, 1, "새 부위 레이어", True),
    ("band", "덧열매: 조각으로 얹음"), (1, 2, "POST layout  (지금 모습의 한 프레임)"), (2, 3, "놓을 자리 제안 요청"), (3, 2, "자리 표시가 찍힌 그림", True), (2, 1, "자리 목록", True),
    (1, 1, "자리 → 조각 기록, 레이어 합성, 영역 밖 0 검사"), (1, 2, "POST save  (편집 기록 + 마스크)"), (2, 4, "기록 검증 후 저장 + 덧열매 차감"), (2, 1, "저장 결과", True),
    (1, 0, "컷씬: 약병 → 새 모습 공개 (결과에 따라 성공/부분/실패)", True)], 1560)

# 3. swap activity
b = ""; steps = [("장식 하나 선택", "통째로 고르기 · 조각 id"), ("바꿀 열매 선택", "덧열매 칸"), ("놓일 모습 계획", "붙는 방식 = 재료 ∩ 부위\n크기 = 재료 비율 × 표면 깊이\n앞뒤 = 옛 조각의 깊이"),
                 ("미리보기", "금색 테두리 · 작게/보통/크게"), ("허용 영역 고정", "옛·새 윤곽 + 두 그림자\n(적용 전에 확정)"), ("그 조각이 없던 레이어를\n기록에서 다시 그림", "가려졌던 풀·피부가 드러남"),
                 ("새 조각 그리기", "옛 조각 기록은 남김"), ("같은 자세 전후 비교", "영역 밖 변화 = 0"), ("저장 · 덧열매 차감", "실패하면 원래 장식 유지")]
for i, (t, d) in enumerate(steps):
    x, y = 40 + (i % 3) * 510, 80 + (i // 3) * 150; b += box(x, y, 430, 110, f"{i + 1}. {t}".replace("\n", " ") if "\n" not in t else f"{i + 1}. " + t.split("\n")[0] + " " + t.split("\n")[1], d)
    if i % 3 < 2 and i < 8: b += arrow(x + 430, y + 55, x + 510, y + 55)
    elif i < 8: b += f"<path d='M{x + 215},{y + 110} v20 h-1020 v20' fill='none' stroke='{LINE}' stroke-width='1.8' marker-end='url(#a)'/>"
b += box(40, 540, 1450, 64, "되돌리기 = 이 편집 기록 하나를 빼는 것. 옛 조각은 지운 적이 없으므로 그대로 돌아온다. 이미지 API 호출 없음.", fill="#fff", stroke=GREEN)
svg("03_swap_flow", 1530, 630, "3. 장식 바꾸기 (꽃 한 송이 → 별 하나)", b)

# 4. data model
def cls(x, y, w, name, fields):
    h = 44 + 21 * len(fields); o = box(x, y, w, h, name, head=GREEN)
    return o + "".join(text(x + 12, y + 58 + i * 21, f, 13, 400, INK, "start") for i, f in enumerate(fields)), h
b = ""; C = {}
for key, (x, y, w, name, fields) in {
    "sp": (40, 80, 300, "Species · 종", ["id, name_ko", "archetype → 체형", "slots: 부위별 허용 열매", "stored: 저장해 둔 그림"]),
    "ar": (40, 290, 300, "Archetype · 체형", ["rig: 뼈대, 걷기/대기 클립", "slots[부위].kind: 표면 | 부위 교체", "site.shape: dome | branch", "site.holds: stand, lie, hang", "perches: 가지 위 설 자리"]),
    "cr": (400, 80, 320, "Creature · 개체", ["id, species", "recipe[부위]: 주 열매, 쓴 열매", "charges[요청 id]: 차감 기록", "saved: 저장 판(rev), 부위별 ops"]),
    "op": (400, 290, 320, "Op · 편집 기록 하나", ["method: pieces | recolor | swap | inpaint", "stroke / patch: 바뀌어도 되는 영역", "estroke / epatch: 그림자 영역", "mix: 주 열매 + 덧열매", "swap: {out: 옛 조각 id, from}", "charge: 차감 토큰"]),
    "pc": (780, 290, 320, "Piece · 장식 하나", ["id (고유)", "material, sprite", "root: 붙는 지점", "height, rot, flip, sink", "posture: stand | lie | hang", "z: 앞뒤 깊이"]),
    "kt": (780, 80, 320, "Kit · 조각 묶음", ["material × 부위(붙는 방식)", "sprites[]: 조각 그림 + 마스크", "layout: 생성에 쓴 배치 가이드", "공용(assets/kits) 또는 개체 전용"]),
    "mt": (1160, 80, 320, "Material · 열매", ["name_ko, palette, 묘사", "attach: 붙는 방식별 속성", "span: 크기 비율", "어느 부위의 주 열매가 되는지"]),
    "wl": (1160, 290, 320, "Wallet · 지갑", ["fruits[열매]: 보유 수", "cost: 주 2, 덧 1", "ledger[]: key(요청 id) → 쓴 열매", "trees: 섬 나무와 수확"])}.items():
    o, h = cls(x, y, w, name, fields); b += o; C[key] = (x, y, w, h)
def link(a, bb, label, side="r"):
    ax, ay, aw, ah = C[a]; bx, by, bw, bh = C[bb]
    return arrow(ax + aw, ay + 30, bx, by + 30, label) if side == "r" else arrow(ax + aw / 2, ay + ah, bx + bw / 2, by, label, lx=ax + aw / 2 + 52, ly=(ay + ah + by) / 2 + 4)
b += link("sp", "ar", "1", "d") + link("cr", "op", "부위마다 0..n", "d") + link("op", "pc", "0..n") + link("kt", "pc", "sprite", "d") + link("mt", "kt", "1..n") if False else ""
b += link("sp", "ar", "체형 1", "d") + link("cr", "op", "부위마다 0..n", "d") + link("op", "pc", "0..n")
b += arrow(C["kt"][0] + 160, C["kt"][1] + C["kt"][3], C["pc"][0] + 160, C["pc"][1], "sprite", lx=C["kt"][0] + 200, ly=(C["kt"][1] + C["kt"][3] + C["pc"][1]) / 2 + 4)
b += arrow(C["mt"][0], 150, C["kt"][0] + 320, 150, "1..n", lx=C["mt"][0] - 30, ly=140) + arrow(C["sp"][0] + 300, 110, C["cr"][0], 110, "", True)
svg("04_data_model", 1520, 520, "4. 데이터 모델 (새 열매·새 종은 데이터 등록으로 추가)", b)

# 5. outcome states
b = ""; S = {"go": (60, 150, "조합하기"), "wait": (330, 150, "컷씬 · 젓기 반복"), "ok": (680, 70, "성공"), "part": (680, 150, "부분 성공"), "fail": (680, 230, "실패"), "unk": (680, 310, "결과 확인 중"), "uns": (680, 390, "저장 안 됨")}
D = {"ok": "약병 → 새 모습 공개 · 쓴 열매 안내", "part": "된 부위만 공개 · 남은 부위 이어서 (같은 요청 id)", "fail": "열매 차감 없음 · 원래 모습 유지", "unk": "서버 기록을 다시 물어 확인 · 두 번 차감하지 않음", "uns": "화면에만 있음을 알림 · 열매 차감 없음"}
for k, (x, y, t) in S.items():
    b += box(x, y, 220, 56, t, fill=GREEN if k == "ok" else CARD) if False else box(x, y, 220, 56, t)
    if k in D: b += text(x + 240, y + 33, D[k], 13.5, 400, INK, "start") + arrow(550, 178, x, y + 28)
b += arrow(280, 178, 330, 178) + text(440, 232, "서버 응답이 올 때까지\n되감기 없이 한 바퀴씩", 12.5)
svg("05_outcomes", 1320, 480, "5. 결과 판정: 컷씬은 서버가 답한 대로 끝난다", b)

# 6. roles
rows = [("열매 조각 그리기", "AI", "재료 속성과 배치 가이드를 주고 조각 시트를 받는다. 처음부터 조각·마스크 단위로 만든다."), ("놓을 자리 제안", "AI", "지금 리블리 모습을 보고 어울리는 자리를 찍는다. 여러 개를 얹을 때만 쓴다."),
        ("부위에 녹여 그리기", "AI", "귀·꼬리·뿔처럼 형태가 바뀌는 부위는 원래 부위 그림을 보여 주고 재료를 입힌다."), ("조각 배치 · 깊이 · 그림자", "코드", "자리 → 조각 기록. 가까운 조각이 앞, 표면 방향에 맞춰 기울임."),
        ("장식 하나 바꾸기", "코드", "기록에서 다시 그린다. 호출 0회, 결과가 매번 같다."), ("색 입히기 · 되돌리기 · 저장/복원", "코드", "편집 기록을 순서대로 다시 합성. 저장한 개체는 호출 없이 열린다."), ("열매 차감", "코드", "요청 id와 저장 토큰으로 한 번만. 실패·취소는 차감 없음.")]
b = box(40, 70, 1440, 40, "", fill=GOLD) + text(180, 96, "일", 15, 700) + text(380, 96, "누가", 15, 700) + text(940, 96, "어떻게, 왜", 15, 700)
for i, (a, who, why) in enumerate(rows):
    y = 118 + i * 58; b += f"<rect x='40' y='{y}' width='1440' height='52' rx='8' fill='{CARD}' stroke='{LINE}'/>" + text(180, y + 31, a, 14.5, 700)
    b += f"<rect x='335' y='{y + 11}' width='90' height='30' rx='15' fill='{GREEN if who == 'AI' else RED}'/>" + text(380, y + 31, who, 14, 700, "#fff9ea") + text(460, y + 31, why, 13.5, 400, INK, "start")
svg("06_ai_roles", 1520, 550, "6. AI가 하는 일과 코드가 하는 일", b)

with sync_playwright() as pw:
    br = pw.chromium.launch(channel="msedge", headless=True); pg = br.new_page(device_scale_factor=2)
    for f in sorted(OUT.glob("*.svg")):
        pg.goto(f.resolve().as_uri()); el = pg.locator("svg"); el.screenshot(path=str(f.with_suffix(".png"))); print(f.with_suffix(".png"))
    br.close()
