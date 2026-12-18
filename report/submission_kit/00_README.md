# 제출용 자료 모음 (Claude Design에 넘길 것)

과제 01 "기존 아바타 서비스에 AI 기능 더하기" · 대상: 리블리 아일랜드 · 프로젝트: 연금 공방 MIXTERIN

## 들어 있는 것
| 파일 | 용도 |
|---|---|
| `01_proposal_content.md` | PDF 본문 초안. 심사 기준 4개(문제 정의, 완성도, AI 활용도, 진행 과정) 순서로 썼다 |
| `02_technical.md` | 기술 파트. 구조, 데이터 모델, 흐름, AI 호출 방식, 배포, 테스트 |
| `diagrams/*.png, *.svg` | 도식 6장 (PNG는 2배 해상도, SVG는 편집용) |
| `images/` | 화면과 결과 그림 |
| `videos/` | 시연 영상 (PDF에는 장면 캡처나 링크로) |

## 권장 페이지 구성 (10~12쪽)
1. 표지 — 한 줄 요약 + `images/tutorial_cutscene_final.png`
2. 문제 정의 — 장면과 아쉬움 표 (본문 1절)
3. 제안 — 6단계 흐름 + `images/tutorial_10_steps.png` (본문 2절)
4. 시연 시나리오 — 튜토리얼 5단계 표, 이어서 "다른 조합" `images/stages_4_same_pose.png`
5. AI 활용 ① — `diagrams/06_ai_roles.png` + 세 가지 역할 표
6. AI 활용 ② — "AI가 하지 않는 일": 인페인팅 → 조각 구조 전환, 달라진 것 4가지
7. 기술 ① — `diagrams/01_system.png`, `diagrams/04_data_model.png`
8. 기술 ② — `diagrams/02_mix_sequence.png`, `diagrams/05_outcomes.png`
9. 기술 ③ — `diagrams/03_swap_flow.png` + `images/swap_other_species_sheet.png` + 측정값 표
10. 완성도 — 실행 방법, 테스트 표, 잘 안 되는 것
11. 진행 과정 — 날짜별 표 + 막힌 점 3가지
12. 지속성, 한계와 다음 단계

## 도식
| 파일 | 내용 | UML 종류 |
|---|---|---|
| `01_system` | 브라우저 / 서버 / 외부 구성 | 컴포넌트 |
| `02_mix_sequence` | 조합하기 한 번의 호출 순서 | 시퀀스 |
| `03_swap_flow` | 장식 바꾸기 9단계 | 액티비티 |
| `04_data_model` | 종, 체형, 개체, 편집 기록, 조각, 키트, 열매, 지갑 | 클래스 |
| `05_outcomes` | 조합 결과 5가지 | 상태 |
| `06_ai_roles` | AI가 하는 일 / 코드가 하는 일 | 표 |

## 그림
| 파일 | 내용 |
|---|---|
| `stages_4_same_pose.png` | 다른 조합의 4단계 (마른 나뭇가지 뿔, 고양이풀 등에 왼쪽만 도라지꽃, 별) |
| `stages_4_back_closeup.png` | 등 확대 4단계 |
| `workshop_stage1~4.png`, `workshop_stage4_back.png` | 단계별 공방 화면 (430×932) |
| `island_stage1~4.png` | 단계별 섬 화면 |
| `swap_preview_gold_outline.png` | 바꾸기 전 미리보기 |
| `swap_recording_strip.png` | 바꾸기 영상의 장면 띠 |
| `swap_other_species_sheet.png` | 9종·11조합 교체 결과 |
| `cutscene_9_species_sheet.png` | 9종 컷씬 |
| `tutorial_10_steps.png`, `tutorial_01~10.png` | 공개 배포본에서 튜토리얼을 따라간 화면 (눈꽃 뿔 + 리본, 도라지꽃 등, 가운데 꽃 → 별) |
| `hero.png` | 저장소 대표 그림 (1600×800, `tools/make_hero.py`로 다시 만듦) |
| `tutorial_cutscene_final.png` | 완성된 스텔라가 나오는 컷씬 장면 |

## 영상
| 파일 | 내용 |
|---|---|
| `swap_flower_to_star.mp4` | 꽃 한 송이 → 별 (38초, 소리) |
| `walk_stage3_before.mp4`, `walk_stage4_after.mp4` | 교체 전후 걷기 |
| `r32_duet_stella.mp4`, `r32_duet_tori.mp4` | 믹스테린 컷씬 |

## 디자인 참고
- 공방의 색: 진녹 `#1f6b47`, 금 `#e3c160`, 적갈 `#7a0b0b`, 종이 `#fbf5e6`, 글자 `#3a2a12`. 도식도 이 색으로 그렸다.
- 게임의 로고·원화는 쓰지 않았다. 다만 스텔라 등 6종은 게임의 종을 과제용으로 다시 그린 것이고, 리블리 아일랜드와 캐릭터의 권리는 ENSAPIA에 있다(저장소 README의 "권리와 그림에 대하여").

## 참고
- 사수 체크인 기록은 이 모음에 넣지 않았다. PDF에서 따로 적는다.
- 그림은 두 조합이 섞여 있다. `tutorial_*`은 배포본 튜토리얼(눈꽃 뿔 + 리본, 등 전체 도라지꽃), `stages_*`·`workshop_stage*`·`island_stage*`·`swap_*`과 `videos/`는 다른 조합(마른 나뭇가지 뿔, 고양이풀 등)이다. 본문 2.3절이 둘을 나눠 설명한다.
- `videos/`의 파일은 "다른 조합"으로 찍은 것이다.
