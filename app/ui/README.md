# Livly Alchemy — Game View UI Kit (`app/ui/`)

Self-contained CSS + original SVG UI kit for the 430px mobile game view (`body.game` in `app/workshop.html`), matched to real Korean-build play screenshots (`research/_local/refs/ui/01_island.jpg` – `06_potion_collection.jpg`).

## Files

| File | Purpose |
|---|---|
| `app/ui/kit.css` | All design tokens (`:root`), shared controls, island HUD, side column, tree bubble & harvest FX, bottom dock + dark-red menu, inventory, and deep-crimson MIXTERIN workshop/bench & brewing overlay styles. |
| `app/ui/icons.svg` | Standalone SVG `<symbol>` sprite containing all original icons and structural ornaments (`ic-*`, `orn-island-base`, `orn-flask`, `orn-star-crest`, `orn-divider`). |
| `app/ui/preview.html` | Static offline preview (`file://`, no server/framework) showing all 5 screens at `430×932` side by side plus shared component states. |
| `app/ui/README.md` | Integration mapping table to `app/workshop.html` and list of remaining mismatches. |

### Integration Note (`icons.svg` & `<defs>`)
- Link `kit.css` inside `app/workshop.html` (or scope under `body.game`). All reset rules use `:where(...)` so they will not override `/lab` styles or single-class component styles.
- Inline the `<svg>` block from `icons.svg` near the top of `<body>` (or reference `icons.svg#id` when served over HTTP). **Keep `width="0" height="0" style="position:absolute;width:0;height:0;overflow:hidden;pointer-events:none"` instead of `display:none`** — Chromium skips `<defs>` linear gradients (`url(#li-g-*)`) inside `display:none` SVGs.

---

## Mapping to `app/workshop.html`

| Kit Class / SVG Symbol | Replaces or Wraps in `app/workshop.html` | Notes |
|---|---|---|
| `.li-phone` | `body.game #app` | 430px mobile frame container (`flex-direction: column`). |
| `.li-ticker` / `--dark` / `--crimson` | *(optional top strip above `#topbar`)* | Slim announcement bar seen at top of real screens `01`–`06`; omit if unwanted. |
| `.li-hud`, `.li-hud-player`, `.li-lv-ring`, `.li-hpbar`, `.li-hud-cur`, `.li-hud-plus` | `body.game[data-screen=island] #topbar` | Replaces the plain cream `#topbar` on the island screen with the real Lv ring + name + `HPwr` pill, gem counter, and coin counter. |
| `.li-sidecol`, `.li-side-btn`, `.li-side-btn--event` | *(new overlay inside `#islandui` / `#stage`)*; `#logbtn` can move into the 3rd (`#ic-book`) circle | Right-edge vertical column (Event, Gift, Book/조합 기록, Mail) with right-edge gold connector stems and `.li-dot` red badges. |
| `.li-island-stage`, `.li-island-base` (`#orn-island-base`), `.li-island-plate-text` | Wraps `#stagehome` / `#stage` (`canvas#view`) on `data-screen=island` | Pure SVG/CSS plinth (`z-index: 1`) sitting behind transparent `canvas#view` (`z-index: 2`). Put `#islandhint` in `.li-island-hint`. |
| `.li-fab`, `.li-fab--left`, `.li-fab--right` | *(optional utility buttons inside `#islandui`)* | Bottom-left/right muted-gold camera & reset circles from `01_island.jpg`. |
| `.li-bubble`, `.li-bubble-ic`, `.li-bubble-cmd` | `#harvest`, `#harvest svg`, `#harvest span` | Translucent glass sphere over tree canopy with `#ic-elixir` (or `#ic-harvest`) and diagonal-to-horizontal thin white `/elixir` callout line. |
| `.li-harvest-fx`, `.li-ripple`, `.li-drop`, `.li-spark` | `#harvestfx`, `#harvestfx i`, `#harvestfx b` | Concentric expanding golden ripples, falling golden tear-drops, and sparkles (no result modal window). |
| `.li-dock`, `.li-dock--open` (`.is-open`), `.li-dock-btn`, `.li-dot` | `#dock`, `#dock button`, `#dock .dot` | 6-item outline nav bar (`/shop`, `/item`, `/livly`, `/move`, `/social`, 9-dot more). Shifts from chestnut brown (`#954b18`) to deep crimson (`#6b1313`) with a smooth curved dome over `[aria-expanded="true"]` / `.is-active`. |
| `.li-dock-menu`, `.li-dock-menu--livly`, `.li-dock-menu-item`, `.li-dock-menu-badge` | `.navmenu`, `#itemmenu`, `#livlymenu`, `.navmenu button`, `.navmenu small` | Stacked dark-red pill menu floating above `/item` or `/livly` with left outline icon (`#ic-menu-*`), centered Korean label, and top-right `.li-dot`. |
| `.li-inv`, `.li-inv-head`, `.li-gold-btn`, `.li-gold-btn--round`, `.li-sort-pill` | `#invsheet .card`, `#invhead`, `.goldbtn`, `.goldbtn.round` | Full-screen white inventory header with 38px round gold `×` close, filter sliders (`#ic-filter`), and `획득 순` sort pill (`#ic-sort-desc`). `.goldbtn` & `.goldbtn.round` are aliased directly in `kit.css`. |
| `.li-inv-tabs`, `.li-inv-tab`, `.li-inv-tabs.has-subtabs`, `.li-inv-subtabs`, `.li-inv-subtab` | `#invtabs`, `#invtabs span`, `.on`, `.off` | 5-tab warm sand bar (`홈 / 메이크업 / 리블리 / 아일랜드 / 나무 열매`) plus optional pale cream sub-tab bar (`All / 원피스 / 상의 / 하의`, ref `03_inventory_home.jpg`). |
| `.li-grid5`, `.li-cell`, `.li-cell-count`, `.li-cell-new`, `.li-cell-rarity` | `#invgrid`, `#traygrid`, `.grid5`, `.cell`, `.cell .n`, `.cell .new`, `.cell.in`, `.cell.off`, `.cell.empty` | 5-column square warm-grey gradient cells (`#dcd8d0 → #c1bab0`) with lowercase `x5` brown count, `NEW` coral badge, optional `R` badge, `.is-selected` gold ring, `.is-dim`, and `.is-empty`. |
| `.li-workshop`, `.li-red-head`, `.li-red-title`, `.li-divider-gold` | `body.game[data-screen=workshop] #app`, `#topbar`, `#toisland`, `#screentitle`, `#logbtn` | Deep velvet crimson screen (`#7a0b0b → #580505`) with round gold close/back button, gold title `연금 공방`, round gold `?` button, and 1px gold hairline divider (`06_potion_collection.jpg`). |
| `.li-mix-card`, `.li-mix-frame`, `.li-mix-arch`, `.li-mix-stage`, `.li-mix-ribbon` | Wraps `#stage` (`canvas#view`), `#badge`, `#chips` on `data-screen=workshop` | Ornate white/teal/gold card frame for **MIXTERIN** with arched title crest, star medallion, parchment stage window housing `canvas#view`, `.li-stage-badge` (`#badge`), `.li-part-chips` (`#chips`), and bottom scrolled ribbon (`스텔라 · 믹스테린`). |
| `.li-motion-bar`, `.li-motion-btn` | `#gmotion` / `#motion` buttons (`걷기 / 대기 / 멈춤 / 편집 전`) | Compact crimson-and-gold pill strip directly below the MIXTERIN card. |
| `.li-bench`, `.li-bench-head`, `.li-bench-row`, `.li-fslot`, `.li-flask` (`#orn-flask`) | `#bench`, `#benchrow`, `.fslot`, `#slotmain`, `#slotsecond`, `#bottle` | Translucent dark-maroon gold-bordered bench with two parchment fruit sockets (`주 열매`, `덧열매`, `owned/needed` counter, `.is-empty` / `.is-short` / `.is-brewing`) and CSS-variable-tinted alchemy flask (`--li-flask-liq`). |
| `.li-mode-row`, `.li-mode-btn` | `#kindrow` (`모습 섞기 / 색만 물들이기`) | Dual pill toggle inside `.li-bench`. |
| `.li-bench-actions`, `.li-pill`, `.li-pill--gold`, `.li-pill--teal`, `.li-pill--plum`, `.li-pill--muted` | `#mixgo` + secondary action (`#logbtn` or brush/transform) | Reference-style side-by-side pills matching `생성` (gold / muted when disabled) and `변신` (deep teal or plum) from `06_potion_collection.jpg`. |
| `.li-tray`, `.li-tray-head` | `#tray`, `#traygrid`, `#trayname` | Compact dark-crimson framed 5-column `나무 열매` picker below the bench. |
| `.li-brew`, `.li-brew-stage`, `.li-brew-svg`, `.li-brew-text` | `#brew`, `#brew svg`, `#brewliq`, `#brewf1`, `#brewf2`, `#brewtext` | Frosted warm-parchment alchemy overlay inside `.li-mix-stage` with swirling fruit tokens, rising bubbles, twinkling gold sparkles, and dark-crimson status pill. |

---

## What Could Not Be Matched 1:1 (and Why)

1. **Typography (System Fonts Only)**
   - The real Korean build uses a custom rounded Korean UI typeface (clean rounded sans for HUD/tabs/menus) and custom condensed decorative serif lettering on the potion cards (`NEOBELMIN` / `PLUSTERIN`). Per kit rules (no downloaded fonts), `kit.css` uses system sans-serif stacks (`Pretendard`, `Apple SD Gothic Neo`, `Noto Sans KR`, `Malgun Gothic`) and system `Georgia`/serif for the `MIXTERIN` arch and island name plate.
2. **Card Botanical Filigree & Game Branding**
   - In `06_potion_collection.jpg`, the inner gold card frame contains dense hand-drawn botanical vine engravings, species silhouettes, and official branding (`NEOBELMIN`, `PLUSTERIN`, `Livly Island`, `ENSAPIA`). Per rules (no tracing official lettering/art), the MIXTERIN frame uses original geometric/botanical SVG curves, a 4-point star medallion, concave corner notches, and the original `MIXTERIN` / `My Island` labels.
3. **Workshop Layout vs. 3-Column Potion Collection Grid**
   - `06_potion_collection.jpg` is a 3-column browsing grid of existing potions (`생성` / `변신` under each small card). Our `연금 공방` bench operates on one active Livly with live canvas painting, two fruit sockets (`주 열매`, `덧열매`), a flask, and an inline `나무 열매` tray; therefore the kit adapts the exact crimson backdrop, gold hairline header, white-framed ornate card aesthetic, and gold/teal pill buttons into a single hero **MIXTERIN** card above a compact bench + tray that all fit within `430×932`.
4. **Island Base Grass Texture & 3D Depth**
   - In `01_island.jpg`, the island plinth has painterly multi-layered grass brushstrokes, flowers, and a tiny creature perched on the plaque. `orn-island-base` reproduces the exact silhouette, scalloped grass rim, wood-grain curves, and riveted gold name plate as clean lightweight vectors so it sits cleanly behind `canvas#view` without clashing with dynamic tree/Livly sprites.
5. **Harvest Confirmation Flow**
   - Real screenshots (`01`–`06`) only confirmed the `/elixir` glass bubble; the exact Korean harvest tap label and result modal remain unconfirmed (`06_harvest_and_potion_ui.md`). Per task spec, the kit implements the `/elixir` glass bubble callout plus golden ripples and falling golden drops directly on the tree, with no result modal window.
6. **Brush/Eraser Region-Editing Controls (`#gtools`)**
   - `app/workshop.html` moves the brush/eraser/selection buttons (`#gtools`) beneath the bench when editing a painted region. They can reuse `.li-motion-bar` / `.li-mode-btn` pill styling directly inside `.li-bench` or a collapsible strip below `.li-bench`, rather than crowding the default 430×932 bench view.
