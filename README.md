# 크로노 크로스 RDE (Steam PC) 한글 패치

CHRONO CROSS: THE RADICAL DREAMERS EDITION의 일본어 슬롯을 한국어로 바꾸는 패치입니다.
번역문은 hospi0의 [PS1 일본판 한글 패치](https://github.com/hospi0/chronocross-kr-patch) 표를 PC판 형식으로 옮겨 씁니다.
함께 들어 있는 RADICAL DREAMERS(텍스트 어드벤처)는 [shk-game-kr-translation/chronocross-kr](https://github.com/shk-game-kr-translation/chronocross-kr)의 번역(CC BY-NC-SA 4.0)을 씁니다.

## 내려받기

**[설치 파일 내려받기 (최신 릴리스)](https://github.com/kein6587/chronocross-rde-kr/releases/latest)**: 릴리스의 `ChronoCrossKorean-<버전>.zip`(0.1.9: 약 14 MB)을 받습니다. 릴리스 노트에 그 ZIP의 SHA-256이 있습니다.

설치 파일에는 게임 파일이 들어 있지 않습니다. 바꾸는 게임 파일(`lang.dat`·`font.dat`·`radicaldreamers.dat`, OpenCross 모드의 `hd.dat`·`ui.dat`)과 오프닝·엔딩 자막 영상은 설치할 때 그 PC의 게임 파일로 만듭니다. 패키지에는 새로 넣는 부분(한국어 글, 한글 글꼴, 한국어 그림)과, 나머지를 원본의 어디에서 가져올지 적은 패치만 있습니다.

### 설치

1. 게임(런처 포함)과 OpenCross를 종료합니다.
2. 받은 ZIP의 압축을 풀고 `ChronoCrossKorean` 폴더의 `설치.bat` 을 더블클릭합니다. 게임 폴더는 자동으로 찾습니다.
   - "Windows의 PC 보호" 창이 뜨면 [추가 정보] > [실행]을 누르세요.
   - 압축을 풀기 전에 ZIP 파일 속성에서 '차단 해제'를 체크하면 이 창이 뜨지 않습니다.
3. Steam에서 플레이를 누르고, 런처 맨 위의 **OPENCROSS** 버튼을 누릅니다. 처음부터 선택되어 있어 Enter만 눌러도 됩니다.
   - 이 버튼은 OpenCross의 `XINPUT9_1_0.dll` 이 있어야 생깁니다(아래 준비물).
   - 공식 실행 파일로 하려면 CHRONO CROSS 버튼을 누릅니다.
   - RADICAL DREAMERS 버튼도 크로노 크로스처럼 런처 언어가 日本語일 때 한국어로 나옵니다(설치하면 런처 언어가 日本語로 바뀝니다).

되돌리려면 `제거.bat` 을 실행합니다. 원본은 게임 폴더의 `ChronoCrossKorean_backup` 에 보관했다가 되돌립니다. 새 판은 이전 판 위에 그대로 설치합니다(먼저 제거하지 않아도 됩니다).

**바뀌는 것**
- 공식 실행 파일과 OpenCross 공통: `data\lang.dat`, `data\font.dat`(대사·메뉴·글꼴), 공식 런처 설정의 언어(일본어 슬롯)
- 공식 실행 파일: `CHRONOCROSS.exe` 의 이름 입력 화면(가나 두 쪽 → 한글 161자, 안내·쪽 이름·버튼의 한국어). 이 패치가 아는 원본이 아니면(게임 업데이트 등) 이것만 건너뜁니다.
- RADICAL DREAMERS: `data\radicaldreamers.dat`(대사 = 일본어 칸, 한글 글꼴, 타이틀 부제), `RADICALDREAMERS.exe`(런처 언어가 日本語일 때 번역 글과 한글 글꼴을 쓰게, 메뉴 문구, 한글 이름 입력)
  - 예전 판(0.1.3~0.1.4)이 공식 런처 설정에 넣은 `RDLangKR` 줄은 지웁니다.
  - 원본 파일이 이 패치가 아는 것과 다르면(게임 업데이트 등) RD만 건너뛰고 나머지는 설치합니다.
- OpenCross가 있을 때만:
  - 조작 안내 이미지, 오프닝 시·엔딩 글 자막 영상, 배경의 글씨 (`mods\ChronoCrossKorean`)
  - 메뉴·전투 명령·이름 입력의 한국어, 자음·모음·받침을 합쳐 쓰는 한글 이름 입력, 대화 로그 창의 글자 칸 확장 (`opencross.exe`를 설치 PC에서 직접 고침)

**오프닝·엔딩 자막 영상 (OpenCross 전용)**
- 패치에 들어 있지 않습니다. OpenCross가 있으면 `설치.bat` 이 게임의 `data\movie.dat` 로 그 PC에서 만듭니다(영상 3개, 약 200 MB).
  - PC에 따라 몇 분 걸립니다(만든 PC에서 3분 30초). 그동안 창을 닫지 마세요.
  - 임시 폴더에 700 MB쯤 빈 공간이 필요하고, 끝나면 지웁니다.
- 만들 수 없으면 이 단계만 건너뜁니다. 그때는 영상 속 글만 일본어로 남습니다.
  - 게임 업데이트로 영상 파일이 바뀐 경우: 새 패치가 필요합니다.
  - Windows N·KN 에디션: '미디어 기능 팩'을 설치한 뒤 `설치.bat` 을 다시 실행합니다.
- 영상 없이 설치하려면 명령 프롬프트에서 `설치.bat -NoMovie` 로 실행합니다.
- 0.1.4까지의 패치가 넣어 둔 영상이 모드 폴더에 있으면 다시 만들지 않고 그대로 둡니다.

## 준비물

### 플레이

- [CHRONO CROSS: THE RADICAL DREAMERS EDITION (Steam)](https://store.steampowered.com/app/1133760/)
- (권장) [OpenCross](https://github.com/sp-hy/OpenCross/releases): `opencross.exe` 와 `XINPUT9_1_0.dll` 을 게임 폴더에 넣습니다.
  - 시작할 때의 주의 화면, 조작 안내 이미지, 오프닝·엔딩 자막, 배경의 글씨, 메뉴 한국어(exe 안에 든 낱말)는 OpenCross에서만 나옵니다. 한글 이름 입력은 OpenCross 없이도 나옵니다(크로노 크로스는 0.1.7부터 공식 실행 파일에서도 161자 가운데 고르기, RADICAL DREAMERS는 자음·모음 입력). 크로노 크로스에서 자음·모음을 합쳐 쓰는 이름 입력은 OpenCross에서만 나옵니다(0.1.10).
  - `XINPUT9_1_0.dll` 은 공식 런처에 OPENCROSS 버튼을 추가합니다. 그래서 Steam의 플레이 버튼으로 OpenCross를 켤 수 있습니다.
    - 게임 파일은 바꾸지 않고, 지우면 버튼이 사라집니다.
    - 이 파일만 빠졌다면 OpenCross 안에서 Esc > Update 탭으로도 설치할 수 있습니다.
  - Steam 실행 옵션(`%command%`)으로 OpenCross를 바로 켜는 방법은 쓸 수 없습니다. OpenCross 0.8.2가 Steam이 붙이는 인수를 받지 않고 꺼집니다.
- 글꼴은 설치하지 않아도 됩니다. 한글 글꼴이 패치 파일(`font.dat`)에 들어 있습니다.

### 직접 빌드 (개발용)

- [Python 3.12](https://www.python.org/downloads/): `pip install numpy pillow fonttools`
- [나눔스퀘어라운드](https://hangeul.naver.com/fonts/search?f=nanum#): B·EB 굵기를 설치합니다. 대사·메뉴 글꼴의 한글 모양입니다.
- [Noto Sans KR](https://fonts.google.com/noto/specimen/Noto+Sans+KR): 대체 글꼴, 마지막 영상(`final`) 자막, 시작 주의 화면(Black·Medium 굵기)
- [Noto Serif KR](https://fonts.google.com/noto/specimen/Noto+Serif+KR): 오프닝·엔딩(`b28end`) 자막
- 오프닝·엔딩 영상(`tools\movie_kr.ps1`)과 배경 글씨(`tools\room_kr.ps1`), 시작 주의 화면(`tools\img_notice.ps1`), RADICAL DREAMERS(`tools\rd_kr.ps1`), 설치 파일(`tools\make_package.ps1`)은 Python 없이 게임과 Windows(.NET Framework, Media Foundation)만 씁니다.
- [RAD Video Tools](https://www.radgametools.com/bnkdown.htm): 이제 필요 없습니다. 0.1.4까지 오프닝 영상을 만들던 방식(`tools\movie_poem.py`, `tools\movie_encode.ps1`)에서만 썼습니다.
- [Neo둥근모](https://github.com/neodgm/neodgm): `fonts\neodgm` 에 포함(OFL). 작은 글꼴의 한글입니다.
- [나눔명조](https://hangeul.naver.com/fonts/search?f=nanum#) ExtraBold: `fonts\nanummyeongjo` 에 포함(OFL, shk 저장소의 사본). RADICAL DREAMERS 글꼴의 한글입니다.
- [사물놀이체](https://callifont.com/product/samulnori/)(캘리폰트): 배경의 붓글씨(`tools\room_kr.ps1`)입니다. 무료지만 로그인해야 받을 수 있고, 폰트 파일은 재배포할 수 없어 저장소에 넣지 않았습니다. 받은 zip을 `fonts\` 에 풀면 됩니다(`fonts\Callifont_Samulnori\TTF\CallifontSamulnori-Medium.ttf`).

## 저작권과 라이선스

자세한 것은 [`LICENSE`](LICENSE)에 있습니다. 설치 파일에는 그 안에 든 것의 저작권 고지와 라이선스 전문(MIT, OFL 1.1, GPL-3.0)을 모은 `라이선스.txt`(원본은 `installer/라이선스.txt`)가 들어 있습니다.

- **코드**(`tools/`, `installer/`, `tests/`): MIT. `tools/rd_kr.cs`·`tools/kr_patch.cs` 의 글꼴 암호 풀기(`RdCrypt`)는 shk 저장소의 `tools/rdcrypt.py`(MIT)를 옮긴 것이라 그 저작권·허락 문구도 함께 적었습니다.
- **크로노 크로스 한국어:** hospi0의 번역을 PC판으로 옮겨 씁니다. hospi0의 번역 표는 이 저장소에 없고, 하위 모듈 `hospi0/` 이 hospi0 저장소의 커밋 `3653125`(v0.91)를 가리킵니다. `text/override.tsv`·`tools/ui_overrides.py` 의 대사 130줄도 그 번역을 PC판 문구에 맞춰 고친 것입니다. 이 저장소의 라이선스는 hospi0의 번역에 미치지 않습니다.
- **RADICAL DREAMERS 번역**(`text/rd/`, `text/rd_fix.json`): CC BY-NC-SA 4.0(shk-game-kr-translation). 출처를 밝히고 비영리로, 고친 것은 같은 라이선스로 배포합니다(`text/rd/README.md`).
- **OpenCross 문자열표**(`text/oc_*.tsv`): 원문이 OpenCross(GPL-3.0)의 문자열이라 GPL-3.0을 따릅니다.
- **글꼴**(`fonts/`): SIL OFL 1.1
- **게임:** 게임 파일과 원문 대사는 이 저장소에 없습니다. 설치 파일에도 게임 파일은 없고, 설치할 때 그 PC의 게임 파일로 만듭니다(아래 '빌드와 배포'). 원문을 가리켜야 하는 곳은 짧은 UI 낱말이나 원문의 해시(`text/rd/` 의 `jh`·`eh`, `text/movie_kr.tsv` 의 `jh`)만 씁니다. 빌드는 각자의 게임 파일로 합니다(`tools\setup.py`).

## 상태 (0.1.10, 2026-12-22)

0.1.10에서 바뀐 것은 하나입니다: OpenCross의 이름 입력에서 RADICAL DREAMERS처럼 자음·모음·받침을 골라 한글을 만들고, 특수문자도 쓸 수 있습니다(0.1.9까지는 가～사 / 아～하 두 쪽의 161자에서 고르기).
- **쪽:**
  - ㄱ～ㅎ 쪽: 위에서부터 자음 19자 두 줄, 모음 20자 두 줄, 받침 27자 세 줄. 글자판 왼쪽에 자음·모음·받침이라고 적고 묶음마다 글자 색을 달리했습니다. 커서가 있는 묶음의 이름표는 주황색이 됩니다. 받침은 칸 아래쪽에 작게 그렸습니다. ㅞ는 칸이 없고 ㅜ 다음에 ㅔ로 만듭니다(가로 10칸에 모음을 두 줄로 맞추려고). 커서는 받침 마지막 줄에서 멈추고, 거기서 아래로 누르면 버튼으로 나갑니다.
  - 특수문자 쪽: 문장부호, 따옴표, 괄호, 단위, 도형, 화살표, 카드 무늬, 음표 등 100자(전각). 영숫자 쪽은 전과 같습니다.
- **합치기:** 자음 다음에 모음을 고르면 한 글자가 되고, 그 글자 다음에 받침을 고르면 붙습니다. 겹모음(ㅗ+ㅏ=ㅘ, ㅜ+ㅔ=ㅞ, ㅡ+ㅣ=ㅢ, ㅑ+ㅣ=ㅒ 등)과 겹받침(ㄹ+ㄱ=ㄺ 등)은 나누어 골라도 됩니다. 그 밖에는 고른 낱자가 그대로 들어갑니다. 바로 앞에 넣은 글자에만 합치고, 커서를 옮기면 새 글자로 칩니다.
- **세이브:** 세이브의 16바이트 이름 칸은 게임 글꼴 코드 표(`kJpGlyphChars`)로 적습니다. 지금까지의 음절 161자는 그 표에 그대로 두어 예전 세이브의 이름이 바뀌지 않습니다. 새 쪽은 이 표를 거치지 않고 따로 둔 표에서 바로 만듭니다. 이 칸에 못 적는 글자가 있어도, OpenCross는 정한 이름 전체를 `ext_save.dat`(UTF-8)에 두고 불러올 때 그것을 먼저 씁니다.
- **글꼴:** 낱자 51자(U+3131~3163)와 받침 27자(U+11A8~11C2)를 `font.dat` 의 일본어 슬롯 글꼴 6개에 더했습니다. 메뉴 글꼴 `ik` 둘에는 거기 없던 특수문자 64자도 더했습니다(`tools\font_jamo.ps1`: 큰 글꼴은 Noto Sans KR, 작은 글꼴은 Neo둥근모와 거기 없는 27자만 Noto Sans KR을 점으로 바꾼 것. 크기·자리·테두리·그림자는 그 글꼴의 '한'에서 잼).
- **만드는 방법:** `tools\oc_name_kr.py` 가 원본마다 고칠 자리를 바이트 패턴으로 찾아(판마다 한 번씩만 나와야 함) `build\opencross\oc_name_kr.json` 을 만들고, `tools\oc_exe_patch.ps1` 이 이것을 명세에 넣습니다. 합치는 코드 172바이트는 `.text` 섹션 끝의 빈 공간에, 그 표는 `.rdata` 끝의 빈 공간에 들어갑니다. 두 쪽의 글자표와 이름표를 그리는 코드, 커서를 막는 코드는 이제 쓰이지 않는 가나 쪽 만들기 코드 자리에 넣었습니다.
  - 설치기는 명세에 있는 원본(v0.8.3, v0.8.4)에만 넣습니다. 모르는 OpenCross 판이면 0.1.9까지의 161자 쪽 그대로 설치하고 그렇게 알려 줍니다.
- **확인한 것:**
  - `tests\oc_name_check.py`: 고친 `opencross.exe`(v0.8.3, v0.8.4)를 Windows가 게임을 켤 때처럼 메모리에 올리고 이름 입력 함수를 직접 불러 봤습니다. 초성·중성·종성 11,172가지와 겹모음·겹받침을 칸을 하나씩 눌러 만든 결과, 무작위 키 48,000번과 커서 이동 80,000번(원본 exe 포함)의 결과가 모두 규칙과 같습니다. 이름표와 칸의 색은 그리기 함수 자리에 기록하는 함수를 넣어 하나하나 견줬습니다. 고친 바이트는 이 고침과 표, 패치의 다른 고침 자리뿐이고, 글꼴 6개에 두 쪽의 글자가 모두 있습니다.
  - 게임 화면(OpenCross v0.8.4, 1280×960, 2026-12-22): `name` 루트로 이름 입력 화면까지 가서 봤습니다(이야기 장면 전). ㅎ, ㅏ, 받침 ㄴ, ㄱ, ㅡ, 받침 ㄹ을 칸마다 눌러 이름 칸에 '한글'이 만들어지는 것, 커서를 따라 이름표가 켜지는 것, 받침 마지막 줄에서 버튼으로 나가는 것, 특수문자 쪽에서 고른 ♥가 이름에 들어가는 것을 봤습니다. 클래식 화면(도트 글꼴, `name_classic` 루트)과 PS1 해상도 화면(`Ps1ResUi`)에서도 두 쪽과 이름표가 나오는 것을 봤습니다. 정한 이름이 대사에 나오는 것은 게임 화면으로는 보지 않았습니다.
  - 설치기 점검(`tests\installer_check.ps1`): 진짜 `opencross.exe` 를 두고 새로 설치 226개(v0.8.4, v0.8.3), 0.1.9 위에 갱신 245개(v0.8.4, v0.8.3), 0.1.7 위에 갱신 245개(v0.8.4), 이날 먼저 공개한 0.1.10(이름표와 특수문자가 없던 것) 위에 갱신 245개(v0.8.4), `opencross.exe` 자리에 다른 exe를 두는 기본 점검 190개 항목이 모두 통과했습니다.

0.1.9에서 바뀐 것은 하나입니다: OpenCross v0.8.4(2026-12-07)에서 새로 생기거나 바뀐 말을 한국어로 옮겼습니다. 패치 명세 하나가 v0.8.3과 v0.8.4를 모두 맡습니다.
- **옮긴 것(v0.8.4에서 52곳 더, 788곳):**
  - 설정 창: 패드 단축키(Pad shortcuts)와 그 설명, Page Up/Down 설명, 디스크 모드의 아트 '모드 (원본+모드)'와 그 설명
  - 치트: 훔치기 필중(Steals never miss)과 그 설명, 바뀐 레어 확률 배율 설명(0.5x 단위, 맨 위 단계 '항상')
  - 모드 탭의 확장 기능 설명과 설정: Floating text 26곳(종류, 원작 메시지 숨기기, 색), Detail panel tweaks 4곳, Party swap 6곳(0.1.8에서 영어로 남았던 줄 포함)
  - 일본어 낱말: Extras 초상화 화면의 안내(보기, 닫기), 전투 중 떠오르는 글자(전투불능, 카운터, ×물리, ×마법). 능력치 이름은 원래 `xlat()` 으로 게임의 메뉴 글을 써서 한국어로 나옵니다.
- **다시 찾은 것:** 0.1.8이 v0.8.4에서 못 찾은 5개 중 둘(자동 전투 설명, Nexus Mods 버튼 설명)은 문구가 아니라 자리가 바뀐 것이었습니다. v0.8.4는 이 둘을 숫자 상수 바로 뒤(16바이트 경계)에 두어 앞에 NUL이 없습니다. 설치기(`Find-OcString`)는 앞에 NUL이 있는 곳이 없으면, 16바이트 경계에 있고 앞의 바이트가 글자가 아닌(제어 문자이거나 UTF-8이 아닌) 곳이 하나뿐일 때 그곳을 고칩니다. 나머지 셋(Always loot와 그 설명, 예전 레어 확률 설명)은 v0.8.4에서 바뀐 문구라, 예전 판 몫(`strings_older`)으로 옮겼습니다.
- **한 명세로 여러 판:** `opencross_patch.json` 에 판마다 원본과 결과의 SHA-256(`known`)이 있습니다. 설치기는 아는 판이면 결과가 그 해시와 같을 때만 쓰고 "(OpenCross v0.8.4)"처럼 판을 알려 줍니다. 모르는 판(새 OpenCross)이면 전처럼 찾는 문자열만 고치고, 못 찾은 수를 알려 줍니다.
- **영어로 남는 것:** 확장 기능 이름(Party swap, Floating text, Detail panel tweaks 등. 0.1.8과 같은 원칙), Floating text의 `Steals`(설정 키와 같은 글자), 그 줄마다 있는 아이콘 스위치의 이름(Enemies, Party, Panel: OpenCross가 이 이름으로 아이콘을 고르고 툴팁에도 씀. 한국어 설명에 적 위·아군 위·아군 패널이라고 적음), 색 고르기 창의 ImGui 문구, `miss!`.
- **확인한 것:**
  - `tools\oc_exe_patch.ps1`(원본 v0.8.3·v0.8.4): 너무 긴 번역 0, 판마다 다른 문자열이 되는 접두 0. 0.1.8 결과와 견주면 바뀐 곳은 옮긴 문구 자리뿐입니다(v0.8.4는 52개: 새로 옮긴 50개와 다시 찾은 설명 2개. v0.8.3은 Party swap 4줄).
  - 0.1.8 패키지와 다른 파일은 `opencross_patch.json`, `installer.ps1`, `manifest.json`·`mod.ini`·`라이선스.txt` 의 버전, `읽어보기.txt` 뿐입니다.
  - 설치기 점검(`tests\installer_check.ps1`): 진짜 `opencross.exe` 를 두고 새로 설치 226개, 0.1.8 위에 갱신 245개 항목이 v0.8.4·v0.8.3 모두 통과했습니다. `opencross.exe` 자리에 다른 exe를 두는 기본 점검 190개도 통과했습니다.
  - 게임 화면으로는 아직 보지 않았습니다.

0.1.8에서 바뀐 것은 하나입니다: OpenCross의 대화 로그 창(설정 > OpenCross > 대화로그)에서 글자 일부가 그려지지 않던 것을 고쳤습니다.
- **원인:** 이 창은 최근 대사 1,000개에 나온 글자를 모두 한 장의 글자 텍스처에 담습니다. 이 텍스처는 가로 2048화소, 세로 최대 4096화소입니다. 대사 글꼴(`kt_70`)의 글자는 한 자가 약 100화소 크기라, 800종쯤에서 텍스처가 가득 찹니다. 그러면 텍스처를 다시 짜면서 들어가지 못한 글자는 그리지 않습니다.
  - 플레이 중인 로그(최근 1,000개, 862종)로 OpenCross의 배치를 그대로 흉내 내 보니, 141자(HD)·179자(클래식)가 그려지지 않았습니다.
  - 원본 일본어 한자도 크기가 같아서 같은 한계가 있습니다.
- **고침:** `opencross.exe` 의 이 상한을 16384로 늘렸습니다(`tools\oc_exe_patch.ps1`, 4바이트, 아래 OpenCross 항목). 같은 흉내에서는 그 로그도, 글꼴의 한글 2,351자 전부도 빠지는 글자가 없습니다.
- **확인한 것:**
  - 원본 exe에 적용한 결과는 0.1.7 결과와 이 4바이트만 다릅니다.
  - 설치기 점검(`tests\installer_check.ps1`): 새로 설치 190개, 0.1.7 위에 갱신 209개, 0.1.6 위에 갱신 207개 항목이 모두 통과했습니다. 이 점검은 `opencross.exe` 자리에 다른 exe를 둡니다.
  - 진짜 `opencross.exe` v0.8.3: 설치기의 함수로 메모리에서 적용한 결과가 사양의 해시와 같습니다. 게임 폴더에 0.1.7 위로 설치해서도 같은 해시가 나왔습니다(2026-12-20).
  - 진짜 exe를 두는 설치기 점검(`-OpenCross`, 그 뒤에 더함): v0.8.4 새로 설치 226개, 0.1.7 위에 v0.8.4로 갱신 245개 항목이 모두 통과했습니다. OpenCross가 스스로 업데이트한 뒤 다시 설치하는 경우도 들어 있습니다.
  - 게임 화면으로는 아직 보지 않았습니다.

0.1.7에서 바뀐 것은 둘입니다: RADICAL DREAMERS의 이름 입력을 한글로 바꿨습니다(자음·모음·받침을 골라 글자를 만들고, 정한 이름이 대사에 나옵니다. 0.1.6까지는 로마자 글자표였고, 대사에는 늘 세르주). 크로노 크로스의 공식 실행 파일에서도 OpenCross와 같은 한글 161자로 이름을 입력합니다(0.1.6까지는 OpenCross에서만). **RD의 이름 입력 화면은 게임 화면에서 확인했고, 대사에 이름이 들어가는 것은 exe의 기계어를 에뮬레이터로 돌려 확인했습니다. 공식 실행 파일의 이름 입력은 exe의 기계어를 에뮬레이터로 돌려 확인했고, 게임 화면으로는 아직 보지 않았습니다. 설치 파일은 설치기 점검(`tests\installer_check.ps1`)으로 확인했습니다**(아래 '확인한 것').

0.1.6에서 바뀐 것은 넷입니다: 설치 파일에서 게임 파일을 뺌(패치만 넣고 설치할 때 그 PC의 원본으로 만듦, ZIP 약 85 MB → 13 MB), OpenCross의 시작 주의 화면 2장을 한국어로, RADICAL DREAMERS의 이름을 본편 번역에 맞춤(세르주, 자코츠 대령, 일란자), 저작권·라이선스 고지(`라이선스.txt`). **0.1.6은 0.1.5 위에 설치해 크로노 크로스와 RADICAL DREAMERS의 한국어가 깨지지 않고 나오는 것을 게임 화면에서 봤습니다. RD의 이름 맞춤은 그 뒤에 바꾼 것이라 파일로만 확인했고, 시작 주의 화면은 OpenCross v0.8.2에서 봤습니다.**

0.1.5에서 바뀐 것은 셋입니다: RADICAL DREAMERS를 일본어 슬롯으로 옮김, 패치에서 영상 파일을 뺌(설치할 때 만듦), 대사·메뉴 텍스트 점검과 수정. **0.1.5의 RADICAL DREAMERS는 첫 화면부터 첫 대사, ESC 메뉴, 게임 안 메뉴까지 게임 화면에서 확인했고, 크로노 크로스의 고친 대사는 파일과 코드로만 확인했습니다**(아래 '확인한 것').

- **대사·표:** hospi0 번역 기준으로 jp.csv 약 2.5만 줄, 시스템 표, 말투 칸을 변환했습니다. PC 전용 UI와 손으로 고친 곳은 370곳입니다(`text\override.tsv`: 표 240칸, 대사 130줄).
  - 0.1.5 텍스트 점검(`tools\text_check.py`): 변환한 글을 일본어 원문과 줄마다 견줘, PS1 표와 PC 대사의 모양이 달라 생긴 문제를 고쳤습니다. 0.1.4 텍스트에서 찾은 것은 전투 대사(`btel_jp.csv`) 맨 앞에 있어야 할 창 태그(`{wmode 32 128}`)가 대사 뒤로 가 있던 185줄, 전투 대사의 끝 줄바꿈이 원문과 다르던 139줄, 줄 끝 태그가 다르던 45줄(전투 대사 41, 대사 4), 표 칸의 줄 수·들여쓰기가 다르던 67칸, 전투 메시지 표(`btmes.txt`)의 줄바꿈(`\n`) 수가 다르던 23칸, 이름 태그 뒤에 이름이 한 번 더 나오던 3줄, 일본어가 남은 2곳 등이고, 0.1.5 빌드에서는 0건입니다.
- **크로노 크로스의 한글 이름 입력 (0.1.7: 공식 실행 파일에도):** 이름 입력의 가나 두 쪽이 한글 두 쪽(가～사: 초성 ㄱ~ㅅ, 아～하: ㅇ~ㅎ, 합쳐 161자)이 되고, 안내(이름을 입력하세요)·영숫자·결정·초기화도 한국어로 나옵니다. OpenCross의 이름 입력과 같은 글자, 같은 자리입니다.
  - 칸 하나는 PS1 게임 글꼴의 코드이고, exe는 그 코드를 `.rdata` 에 든 표(UTF-16)로 글자로 바꿉니다. 가나 두 쪽의 코드 161개가 가리키는 표 항목을 한글로 바꿨습니다(OpenCross 이름 입력표 `kJpGlyphChars` 와 같은 코드·음절). 입력한 이름은 RDE가 `ext_save.dat` 에 UTF-8로 두고 언어의 글꼴로 그리며, `font.dat` 의 일본어 슬롯 글꼴(`kb`, `kt`, `ik`)에 이 글자가 모두 있습니다.
  - `tools\cc_exe_patch.py` 가 `build\cc\cc_exe_patch.json`(exe 바이트 고침 9곳, 399바이트)을 만들고, 설치기는 원본 해시가 맞을 때만 고칩니다(원본은 `ChronoCrossKorean_backup`. 맞지 않으면 이것만 건너뜀).
  - 한계: 정해진 161자에서 고릅니다. RADICAL DREAMERS처럼 자음·모음으로 글자를 만들려면 이름 입력 코드를 새로 짜야 합니다. OpenCross는 0.1.10에서 그렇게 했고(위 0.1.10 항목), 공식 실행 파일은 아직 161자입니다.
  - 확인한 것: `tests\cc_name_check.py` 문제 0(exe의 기계어를 에뮬레이터로 돌려 원본과 견줌: 표를 읽는 칸 282개 중 바뀐 것은 가나 두 쪽의 161칸뿐이고 각각 OpenCross와 같은 음절, 화면의 말 6개, 고친 바이트가 표 항목과 말 자리뿐, 글꼴에 모든 글자). 게임 화면으로는 아직 보지 않았습니다.
- **RADICAL DREAMERS (0.1.5: 일본어 슬롯):** shk-game-kr-translation의 번역 7,719줄(`text/rd/`, CC BY-NC-SA 4.0)을 `translate.txt` 의 **일본어 칸**에 넣었습니다. 한글 2,401자(완성형 2,350자 전부와 낱자 51자: 대사·메뉴의 글자와 이름 입력으로 만들 수 있는 글자. 0.1.6까지는 대사·메뉴에 쓰인 1,226자)는 나눔명조 ExtraBold로 글꼴 3개(본문 `ENFONT`, 기울임 `ENFONTI`, 이름 입력 `ENFONTN`)에 더했습니다. 타이틀의 부제 그림(`nusumenai_JP.png`)도 「― 훔칠 수 없는 보석 ―」으로 바꿨습니다.
  - RD의 일본어 모드는 `translate.txt` 를 읽지 않고 롬의 일본어를 그대로 그립니다(일본어 칸을 고쳐도 화면이 그대로였습니다). 그래서 `RADICALDREAMERS.exe` 를 고쳐, 런처 언어가 일본어(`config.ini` 의 `Language=5`)일 때 RD가 번역 글 모드(영어가 쓰는 모드)로 돌면서 글의 칸·메뉴 문구·부제 그림은 일본어 슬롯에서 가져오게 했습니다(`tools\rd_kr.json` 의 `exe`, 36곳). 크로노 크로스와 똑같이 런처 언어 日本語 = 한국어입니다.
  - 다른 런처 언어는 원래대로입니다. 영어 칸과 영어 메뉴 문구는 건드리지 않아, 런처에서 English를 고르면 영어 RD가 나옵니다.
  - 0.1.3~0.1.4는 번역을 영어 칸에 넣고 `config.ini` 의 `RDLangKR` 키로 골랐습니다. 그 줄은 0.1.5 설치기가 지웁니다.
  - 첫 화면(가운데 정렬): 이 화면의 줄은 앞에 빈칸을 넣어 가운데로 보냅니다. 번역문의 빈칸 수가 한글 폭과 맞지 않아 한쪽으로 쏠렸던 줄을, 만든 글꼴의 글자 폭으로 줄의 가운데가 영어 줄의 가운데와 같아지게 빈칸 수를 다시 셉니다(`tools\rd_kr.json` 의 `centre`).
  - 번역 시트는 그대로 두고, 빌드할 때 28곳만 고칩니다(`text\rd_fix.json`). 화면 모양이 어긋나는 9곳(들여쓰기 5곳, 다음 행과 붙는 말줄임표 2곳, 글꼴에 없는 전각 빈칸 2곳), 본편과 다르게 옮긴 이름 16곳, `[NAME]` 바로 뒤에서 이름의 받침에 따라 모양이 바뀌는 조사 3곳(은 2곳, 이라고 1곳: 받침과 상관없는 꼴로)입니다.
  - 본편과 다르게 옮긴 이름은 본편(hospi0 번역)을 따릅니다(0.1.6): 주인공 세르주(이름 입력의 기본 이름, 0.1.5까지는 세르쥬), 리델의 아버지 자코츠 대령(시트는 사골 대좌·바이퍼 장군, 그를 부르는 장군님: 5곳), 하얀 성검 일란자(시트는 일란저: 11곳). 두 번역에 함께 나오는 다른 이름(키드, 길, 리델, 야마네코, 루카, 얼어붙은 불꽃, 아카시아 용기사단, 그랜드리온, 파레포리 등)은 이미 같습니다.
  - exe의 메뉴 문구도 한국어입니다: 게임 종료, 처음부터, 이어서 하기, 데이터 없음, 스테레오·모노·서라운드, 이름 입력, START/Space로 결정. START·Space 아이콘은 영어 문장의 빈칸 자리에 그려져서, 한국어 문장도 같은 자리에 빈칸을 뒀습니다.
  - ESC 메뉴·종료 확인 창·조작 도움말은 런처 언어를 따라 `lang.dat`·`font.dat` 의 일본어 슬롯(크로노 크로스와 같은 한국어)을 읽습니다. 0.1.4까지는 영어였습니다. ESC 메뉴, 키 바인딩 화면, 조작 도움말이 한국어로 나오는 것을 게임 화면에서 봤습니다(종료 확인 창은 보지 않음). 조작 도움말의 `Ok` 는 일본어판 원문(`ui_configmenu.txt` 66)도 `Ok` 라 그대로 둡니다.
  - 한글 이름 입력(0.1.7): 글자표가 자음 19자·모음 21자·받침 27자 줄과 로마자 대문자·소문자 줄이 되고, 앞의 세 줄 왼쪽에 자음·모음·받침이라고 적힙니다(커서는 그 칸을 건너뜀). 자음 다음에 모음을 넣으면 한 글자가 되고, 받침 없는 글자 다음에 받침을 넣으면 그 글자에 붙습니다. 그 밖에는 고른 낱자가 그대로 붙고, 지우기는 한 글자(음절)씩입니다. 아래 안내 줄에 `[Enter] 입력`, `[Backspace] 지우기` 를 더했습니다. 기본 이름은 세르주이고, 정한 이름이 대사의 `[NAME]` 자리에 나옵니다.
    - RD의 이름 입력은 롬의 코드입니다(글자표 칸을 고르면 이름 끝에 붙임). exe가 롬 코드 대신 돌리는 갈고리(hook)에 글자 합치기를 더하고, 글자표·줄 이름·안내 줄·기본 이름을 언어 5일 때만 바꿨습니다. `tools\rd_name_kr.py` 가 이 기계어와 자료를 만들어 `tools\rd_name_kr.json`(exe 바이트 고침 17곳, 글꼴에 넣을 글자)에 적고, `tools\rd_kr.json` 의 `name_entry` 가 그 파일을 가리킵니다. 다른 런처 언어의 이름 입력은 원래대로입니다.
    - 0.1.6까지는 대사의 `[NAME]` 을 빌드할 때 세르주로 바꿔 넣었습니다. 이름 입력은 로마자 글자표 그대로라 거기서 정한 이름은 대사에 나오지 않았습니다(shk 패치와 같은 방식).
    - 한계: 글꼴에는 완성형 2,350자만 있어, 그 밖의 글자(예: 똠)는 만들 수는 있어도 화면에 제대로 나오지 않습니다. 안내 줄은 기본 키만 적습니다(키 설정을 바꾸거나 패드를 쓰면 다른 키). 0.1.6까지의 판으로 시작한 저장 데이터는 그때 정한 로마자 이름(기본 Serge)이 대사에 나옵니다.
  - 영어로 남는 것: 시작할 때 나오는 조작 안내 그림 2장(`hd.dat` 의 `userguide/rdsteampad_<언어>.png`, `rdsteamkey_<언어>.png`: 일본어판 그림은 일본어라 영어판을 씁니다), 키 그림
  - 확인한 것
    - 게임 화면(한글 이름 입력, 2026-12-05): 자모 글자표와 줄 이름, 안내 줄, 받침까지 합친 글자, 지우기, 결정. 정한 이름이 대사에 들어가는 것은 게임 화면으로는 보지 않았습니다.
    - 파일과 코드(한글 이름 입력): `tests\rd_name_check.py` 문제 0(exe의 기계어를 에뮬레이터로 돌림: 글자 해석, 글자표 칸, 글자 합치기 11,172가지와 무작위 3,000개, 기본 이름, 대사의 `[NAME]` 에 정한 이름이 들어가는지), `tools\text_check.py --rd` 문제 0, 빌드한 exe·dat·글꼴이 게임에서 시험한 것과 바이트까지 같음
    - 설치 파일(0.1.7): `tests\installer_check.ps1` 새로 설치 190개, 0.1.6 위에 갱신 207개, 0.1.5 위에 갱신 203개 항목 모두 통과(공식 실행 파일의 이름 입력 고침 포함). 설치기가 만드는 `RADICALDREAMERS.exe` 는 게임에서 시험한 것과 해시가 같고, `radicaldreamers.dat` 은 멤버 내용이 같습니다(부제 그림만 PNG 압축이 다름). 0.1.6 패키지와 견줘 바뀐 파일은 RADICAL DREAMERS 패치, RD exe 고침 목록, 공식 exe 고침 목록(`cc_exe_patch.json`, 새 파일), 설치기(`installer.ps1`), 버전 표기, 안내문·라이선스뿐입니다.
    - 게임 화면(0.1.6, 0.1.5 위에 설치, 2026-12-04): 한국어가 깨지지 않고 나옴(이름을 본편에 맞추기 전의 빌드)
    - 게임 화면(0.1.5, 일본어 슬롯, 2026-12-04, 1920×1080): 첫 화면, 프롤로그, 이름 입력(문구와 START·Space 아이콘), 첫 대사(줄바꿈, ▽), ESC 메뉴·키 바인딩 화면·조작 도움말, 게임 안 메뉴(I: 게임 종료, 스테레오, 데이터 없음)
      - 첫 화면의 한국어 줄은 가운데가 게임 화면 가운데에서 오른쪽으로 11px입니다(빈칸 하나가 약 12.5px). 같은 화면의 다른 두 줄도 오른쪽으로 8px, 18.5px라 그 사이에 옵니다.
    - 게임 화면(0.1.3, 영어 칸일 때): 오프닝, 타이틀, 이름 입력, 대사(기울임 포함), 선택지, 게임 안 메뉴
    - 파일과 코드(0.1.5): 고친 exe의 해시, 일본어 칸 7,718줄, 영어 칸 그대로, 글꼴에 없는 글자 0, 영어 칸과 견준 줄 모양(`tools\text_check.py --rd`), 설치·갱신·제거(`tests\installer_check.ps1`)
    - 파일과 코드(0.1.6, 이름 맞춤): `translate.txt` 에서 바뀐 191행(일본어 칸)이 모두 이 이름 바꿈뿐이고 다른 칸과 멤버는 그대로, `tools\text_check.py --rd` 문제 0
    - 아직 못 본 것: 타이틀 화면(부제 그림, 처음부터·이어서 하기), 조작 안내 그림, 선택지, 기울임 대사, 저장·불러오기, 종료 확인 창, 0.1.6에서 바꾼 이름이 나오는 장면, 이름 입력에서 정한 이름이 나오는 대사
- **글꼴:** 나눔스퀘어라운드(큰 글꼴)와 Neo둥근모(작은 글꼴)를 썼습니다.
- **OpenCross (확인한 버전 v0.8.3, v0.8.4):**
  - 0.1.9의 명세 하나로 두 판을 고칩니다(위 0.1.9 항목). 설치기의 함수로 메모리에서 적용하면 v0.8.4에 UI 문자열 788곳, v0.8.3에 745곳이 들어가고, 두 판 모두 이름 입력표 161칸, 설정 창 글꼴, 대화 로그 고침이 들어갑니다. 2026-12-20에 파일로 확인했고, 게임 화면으로는 보지 않았습니다.
    - 대화 로그 고침 자리는 v0.8.3과 v0.8.4에서 같은 함수(`pack_glyphs`, 5,542바이트)의 같은 자리입니다. 두 판의 이 함수에서 다른 바이트는 코드가 옮겨지며 바뀐 호출·RIP 상대 주소뿐입니다.
    - v0.8.4의 새 문구는 GitHub의 소스 비교(v0.8.3...v0.8.4)와 두 exe의 `.rdata` 문자열 비교로 찾았습니다.
    - DetailedDescriptions(Detail panel tweaks)의 설명 상자(`ui/scroll_text.cpp`)는 U+3000~U+FFEF를 아무 데서나 줄을 바꿀 수 있는 글자로 봅니다. 한글 음절도 이 범위라 한글을 글자 단위로 줄바꿈합니다.
  - 시작 주의 화면 2장(무단 배포 주의, 미성년자 안내: 모드의 `ui.dat`, `tools\img_notice.ps1`). 공식 실행 파일도 같은 그림을 띄우지만 그쪽은 일본어 그대로입니다.
    - 게임 화면은 OpenCross v0.8.2에서 `tests\boot_shots.ps1` 로 봤습니다. v0.8.3도 이 그림을 모드에서 읽는 것은 소스로만 확인했습니다.
  - 조작 안내 이미지, 상태 표시 이미지
  - 자막 영상 3개: 오프닝 `a01op`(시 2연, 12줄), 엔딩 `b28end`(엔딩의 글 3연, 18줄), `final`(마지막 글 4줄)의 일본어 글을 지우고 한국어로 얹습니다. 엔딩의 글은 hospi0 번역에 없어 새로 옮겼습니다(`text/movie_kr.tsv`).
    - 0.1.5부터 영상은 패치에 넣지 않고 설치할 때 만듭니다. 패키지에는 한국어 줄을 그린 그림(`payload\movie\<영상>.layers`, 합쳐 1 MB 미만)과 만드는 프로그램의 소스(`movie_kr.cs`)만 있습니다. 설치기가 그 PC의 `csc.exe`(.NET Framework)로 컴파일해 게임의 `data\movie.dat` 에서 여섯 언어판을 꺼내 만듭니다.
    - 설치기가 만드는 영상의 그림(인코딩 전 프레임)은 빌드할 때 만든 것과 프레임마다 같습니다. 이 PC에서 `tools\movie_kr.ps1 -AsInstalled` 로 모든 프레임의 해시를 견줘 확인했고, 다른 PC에서는 아직 시험하지 못했습니다.
  - 배경의 글씨: 아르니 촌장(라디우스) 집 족자 「선택받은 자의 황홀과 불안」(0.1.2, `tools/room_kr.json`). 문장은 대사(1:473#9~11)의 번역을 따랐고, 글씨는 흘림 붓글씨(사물놀이체)입니다. 왼쪽 아래 작은 서명은 원본 그대로 둡니다. 획이 넷이라 ゴンジー(곤지, 촌장이 자리를 비울 때 대신 맡는 마을 사람, 1:467)로 보이기도 하지만, 일본 공략·위키 사이트에도 이 서명 이야기가 없어 확정하지 못했습니다. 대사에 나오는 다른 표지·벽보와 여러 방을 살폈지만, 문장으로 읽히는 글씨는 이것 하나였습니다(무늬 같은 글씨나 한 글자 표식은 그대로 둡니다).
  - `opencross.exe` 의 일본어 UI 151곳, 한글 이름 입력(0.1.10부터 자음·모음 합치기. 세이브의 이름 칸이 쓰는 표에는 음절 161자)
  - `opencross.exe` 의 설정 창(Esc): 탭, 항목, 도움말, 버튼, 알림 약 590곳과 가이드 오버레이·멀티플레이 채팅(0.1.2, `text/oc_ui_*.tsv`). 설정 창 글꼴(ImGui)을 맑은 고딕으로 바꾸고 글자 범위에 한글을 넣었습니다.
  - `opencross.exe` 의 대화 로그 창(0.1.8): 이 창은 ImGui가 아니라 게임 글꼴(일본어 슬롯은 `kt_70`)로 그립니다. 글자 텍스처(`render/text_batch.cpp` 의 `TextBatch`)의 세로 상한 `kMaxAtlasHeight` 를 4096에서 16384로 늘렸습니다.
    - v0.8.3의 `pack_glyphs` 에 이 상수가 세 곳에 컴파일되어 있습니다: 넘침 검사(`cmp eax, 1000h`), 텍스처 높이 상한(`mov eax, 1000h` / `test edx, 0FFFFF000h`), 갱신 영역의 초기값.
    - 넘침 검사와 높이 상한은 둘 사이의 바이트 전부를 한 고침으로 묶었습니다. 한쪽만 바뀌면 텍스처 버퍼를 넘어 쓰므로, 그 바이트열이 그대로 있는 판에서만 둘 다 고칩니다.
    - 텍스처는 쓰는 줄만큼만 커집니다(그 로그로 약 4,600줄). D3D12와 Vulkan은 16384까지 허용합니다.
    - 영어로 남는 것: OpenCross가 이름으로도 쓰는 단어(`opencross.ini`·`mod.ini` 의 섹션·키와 같은 문자열 `Game`, `Language`, `Display`, `Mods`, `Debug`, `Enabled`...: MSVC가 같은 문자열을 하나로 합쳐 번역하면 설정을 못 읽습니다), 한글이 들어갈 자리가 모자란 짧은 말(`Auto-save`, `Monitor`, `Style`...), 숫자 표시, 디버그용 수치와 스크립트 이름
- **남은 일:**
  - OpenCross: 정한 이름이 대사에 나오는 것을 게임 화면에서 확인
  - 공식 실행 파일: 한글 이름 입력을 게임 화면에서 확인, 자음·모음 이름 입력(OpenCross는 0.1.10에서 됨). exe 안에 컴파일된 일본어 낱말(메뉴·전투 명령·상태 이상·능력치·상점 등: 가나·한자가 두 글자 이상인 UTF-8 문자열 73개. OpenCross에서는 `opencross.exe` 를 고쳐 한국어)
  - 공식 실행 파일용 안내 이미지·영상·배경: `hd.dat` 재포장과 Bink 2 인코더 라이선스가 필요합니다.
  - 엔딩 영상·족자 번역 검수, 배경 글씨 더 찾기, 클래식(SD) 모드, 실제 플레이 점검
  - RADICAL DREAMERS: 아직 못 본 화면(타이틀, 선택지, 기울임 대사, 저장·불러오기, 0.1.6에서 바꾼 이름과 이름 입력에서 정한 이름이 나오는 장면) 확인, 조작 안내 그림, 번역 검수(shk 시트 7,719줄 중 검수 표시는 52줄)
  - 설치할 때 만드는 파일(게임 파일, 영상): 다른 PC(다른 Windows·CPU)에서도 같은 결과가 나오는지, 걸리는 시간

## 폴더

| 폴더 | 내용 |
|---|---|
| `tools/` | 변환·빌드·패키지 스크립트 |
| `installer/` | 설치기 원본(`installer.ps1`, `읽어보기.txt`, `라이선스.txt`) |
| `text/` | 수작업 덮어쓰기(`override.tsv`), OpenCross exe 문자열표(게임 메뉴 `oc_exe_strings.tsv`, 설정 창 `oc_ui_*.tsv`), 오프닝·엔딩 영상의 글(`movie_kr.tsv`: 원문 대신 원문의 해시 `jh`), RADICAL DREAMERS 빌드 때 고치는 곳(`rd_fix.json`) |
| `hospi0/` | 하위 모듈: [hospi0/chronocross-kr-patch](https://github.com/hospi0/chronocross-kr-patch)의 커밋 `3653125`(v0.91). 번역 표는 `my files/tsv/` |
| `text/rd/` | RADICAL DREAMERS 번역 시트(shk-game-kr-translation, CC BY-NC-SA 4.0, `text/rd/README.md`) |
| `fonts/neodgm/` | Neo둥근모(OFL) |
| `fonts/nanummyeongjo/` | 나눔명조 ExtraBold(OFL): RADICAL DREAMERS 글꼴의 한글 |
| `tests/` | OpenCross 화면 점검 스크립트(`run_route.ps1`, `routes/*.txt`, 시작 화면 `boot_shots.ps1`), RADICAL DREAMERS 화면 점검(`rd_check.ps1`), 한글 이름 입력 점검(OpenCross `oc_name_check.py`, RD `rd_name_check.py`, 공식 실행 파일 `cc_name_check.py`, x86 에뮬레이터 `x86emu.py`), 설치기 점검(`installer_check.ps1`) |

저장소에 넣지 않는 폴더(`.gitignore`):
- `backup/` `orig/`: 게임 원본(`lang.dat`, `font.dat`, `CHRONOCROSS.exe` 등)과 그 압축 해제본. `tools\setup.py` 로 만듭니다(RADICAL DREAMERS 원본은 `tools\rd_kr.ps1`).
- `build/`: 빌드 결과
- `work/`: 0.1.4까지 오프닝 영상 프레임을 풀던 작업 폴더
- `dist/`: 설치 파일 패키지(빌드 결과)
- `ps1/`: 하위 모듈 대신 hospi0의 번역 표 사본을 둘 때(`ps1/tsv/`). 표에 게임의 일본어 원문이 있어 올리지 않습니다.
- `ext/`: RAD Video Tools 등 외부 프로그램(지금은 쓰지 않음)
- `fonts/` 의 `neodgm/`·`nanummyeongjo/` 밖: 재배포할 수 없는 사물놀이체(`fonts/Callifont_Samulnori/`, 직접 받습니다)와 견줘 본 후보 글꼴

## 빌드와 배포

hospi0의 번역 표는 하위 모듈로 받습니다(처음 한 번). `tools\cc_text.py` 가 `hospi0\my files\tsv` 를 읽고, 없으면 `ps1\tsv` 를 읽습니다.

```powershell
git submodule update --init
```

`tools\setup.py` 는 **원본** 게임 파일로 실행합니다. 이미 패치를 설치했다면 `제거.bat` 이나 Steam의 '게임 파일 무결성 확인'으로 원본을 먼저 되돌리세요.

```powershell
python -I tools\setup.py
python -I tools\ui_overrides.py
python -I tools\cc_text.py
python -I tools\cc_font.py
python -I tools\oc_name_kr.py
powershell -ExecutionPolicy Bypass -File tools\font_jamo.ps1
python -I tools\cc_pack.py
python -I tools\img_status.py
python -I tools\img_guide.py build
powershell -ExecutionPolicy Bypass -File tools\img_notice.ps1
powershell -ExecutionPolicy Bypass -File tools\oc_exe_patch.ps1
python -I tools\cc_exe_patch.py
```

- `setup.py`: `backup\` 에 원본(`lang.dat`, `font.dat`, `CHRONOCROSS.exe`)을 복사하고 `orig\lang` 에 풉니다.
- `ui_overrides.py`: `text\override.tsv` 를 만듭니다.
- `cc_text.py`: `build\lang\*` 를 만듭니다.
- `cc_font.py`: `build\font.dat` 를 만듭니다.
  - 그다음 `tools\font_jamo.ps1` 로 이름 입력의 낱자(U+3131~3163, 받침 U+11A8~11C2)와 특수문자를 일본어 슬롯 글꼴 6개 가운데 없는 곳에 더합니다(.NET Framework의 `csc.exe`, 이 PC의 Noto Sans KR. 글자 목록 `build\opencross\oc_name_chars.txt` 는 `oc_name_kr.py` 가 만드니 그것을 먼저 돌립니다). 글꼴을 새로 만들지 않고 이전 패키지의 것에 더하려면 `-FromPackage <패키지 폴더>`. 미리보기: `build\report\font_jamo_preview.png`
- `cc_pack.py`: `build\lang.dat` 를 만듭니다.
  - 그다음 `python -I tools\text_check.py --rd` 로 만든 글을 원문과 견줘 봅니다(아래 '확인 방법').
- `img_status.py`, `img_guide.py build`: `build\hd\*`(상태 표시와 조작 안내 이미지)를 만듭니다.
- `img_notice.ps1`: 게임을 켜면 처음 나오는 주의 화면 2장(`data\ui.dat` 의 `notice.png`, `notice2.png`)의 한국어판 `build\ui\*.png` 를 만듭니다. 전후 비교: `build\report\notice_preview.png`. Python 없이 돕니다.
  - 일본어 글만 검게 지우고 그 자리에 한국어를 그립니다. 제목은 같은 색·높이·가운데 맞춤으로 그리고(첫 장은 경고 표지를 글과 함께 옮김), 본문은 같은 색·줄 간격·정렬로 그립니다. 위아래 선과 빛번짐은 원본 그대로입니다. 지울 줄의 위아래 끝이 원본에서 검지 않으면(다른 그림이면) 멈춥니다.
  - 원본 그림은 PNG를 직접 풀어 읽습니다(GDI+는 `pHYs` 해상도로 크기를 바꾸고 `gAMA` 를 적용할 수 있음). 결과는 원본과 같은 헤더·청크·줄 필터로 씁니다.
  - 글꼴: 본고딕(Noto Sans KR Black·Medium, OFL). 일본어 원본 글꼴과 같은 계열입니다. 이 글꼴은 빌드하는 PC에만 있으면 됩니다(패키지에는 그림의 화소 차이만 들어감).
  - 한국어 문장은 스크립트 맨 위에 있습니다. `_` 는 줄을 바꾸지 않는 빈칸입니다.
- `oc_name_kr.py`: OpenCross의 자음·모음 이름 입력. `backup\opencross_*.exe` 마다 고칠 자리(글자를 써넣는 코드, 가나 두 쪽을 만드는 코드, 칸을 그리는 호출, 아래 키를 처리하는 두 곳, 쪽 버튼, 섹션 끝의 빈 공간)를 바이트 패턴으로 찾아 `build\opencross\oc_name_kr.json` 을 만듭니다. 특수문자 100자(`SYMBOLS`)와 묶음의 색(`TINTS`)도 여기서 바꿉니다. 쪽의 배치와 기계어가 하는 일은 그 스크립트 맨 위에 적었습니다. 배치 확인: `build\report\oc_name_jamo.txt`
- `oc_exe_patch.ps1`: `build\opencross\opencross_patch.json`(설치기가 사용자의 `opencross.exe` 에 적용하는 명세)과 시험용 `build\opencross\opencross_<버전>.exe`(가장 새 판은 `opencross.exe` 로도)를 만듭니다. Python 없이 돕니다(`oc_name_kr.json` 은 먼저 만들어 둡니다).
  - 기준 원본: `backup\opencross_<버전>.exe` 전부(설치기가 게임 폴더 `ChronoCrossKorean_backup\opencross_<해시>.exe` 에 보관한 원본을 판 이름으로 복사. 지금은 v0.8.3, v0.8.4). 파일 버전 순으로 늘어놓고, 가장 새 판이 기준입니다. 골라 쓰려면 `-Original "<exe>|<exe>"`.
  - 명세 하나가 그 판들을 모두 맡습니다: `strings`(가장 새 판에 있는 행. 설치기는 못 찾은 수를 셈), `strings_older`(예전 판에만 있는 행: 새 판이 문구를 바꾸거나 뺀 것. 세지 않음), `known`(판마다 원본과 설치 결과의 SHA-256. 설치기는 아는 판이면 결과가 이 값일 때만 씀). 찾기와 고치기는 설치기의 함수(`Find-OcString`, `Patch-OpenCross`)를 그대로 써서, `known` 의 해시가 곧 설치기가 만드는 것입니다.
  - 새 OpenCross 판이 나오면: 그 원본을 `backup\opencross_<버전>.exe` 로 두고 돌립니다. 새 판에 없는 행은 `strings_older` 로 가고, 어느 판에도 없는 행은 문제로 알립니다. 새로 생긴 문구는 이 스크립트가 찾지 않으니, 먼저 `tools\oc_new_strings.py` 로 찾아 `text\oc_*.tsv` 에 더합니다(아래).
  - `oc_new_strings.py`(Python): 새 판이 바꾼 문자열을 찾고, 다시 만든 명세를 확인합니다. 일본어는 글자 수(`<n>`)로 가려 출력합니다. 쓰는 차례는 이렇습니다.
    1. `python -I tools\oc_new_strings.py fetch v<이전> v<새>`: GitHub의 소스 비교(`compare/<이전 태그>...<새 태그>`)를 `build\opencross\compare_v<이전>_v<새>.json` 으로 받습니다.
    2. `python -I tools\oc_new_strings.py new backup\opencross_<이전>.exe backup\opencross_<새>.exe --compare <그 json>`: 새 판에만 있는 문자열을 나온 소스 파일별로, 덮는 표 행과 함께 보여 줍니다. 표 행이 없는 화면 문구를 옮겨 넣습니다.
       - `xN` 이 붙은 문구는 새 코드에 N번 나옵니다. 그중 하나라도 이름·ini 키·아이콘 키이면 영어로 둡니다(같은 문자열은 exe에 하나뿐이라 함께 바뀜).
       - 그 밖에 새 판에 없어진 행(`strings_older` 로 감), 문자열 둘 이상에 걸리는 접두 행, 이미 옮긴 문구를 새 코드가 다시 쓰는 곳도 알려 줍니다.
       - 소스 줄을 찾지 못한 짧은 문자열은 대부분 데이터 바이트라 수만 셉니다. 메시지처럼 보이는 ASCII 문구만 늘어놓고, 전부는 `--all` 로 봅니다. 가린 문자열은 `--show n12,n30` 처럼 번호로 골라 봅니다.
    3. 코드에서 어떻게 쓰이는지는 `hunks <json> <파일 이름 일부> [--grep <정규식>] [--context]` 로 봅니다(가려서 출력).
    4. `python -I tools\oc_name_kr.py`(이름 입력의 고침 자리를 새 판에서 찾음. 못 찾으면 그 판은 음절 쪽으로 남음)와 `oc_exe_patch.ps1` 로 명세를 다시 만들고, `python -I tests\oc_name_check.py <원본> <결과 exe>` 로 이름 입력을 점검합니다. 그 뒤 `cmp <원본> <이전 결과 exe> <새 결과 exe>` 로 바뀐 문자열을 하나씩 확인합니다. `sites build\opencross\opencross_patch.json <원본 exe들>` 로는 바이트 고침(설정 창 글꼴 범위, 대화 로그)이 판마다 같은 함수의 같은 자리에 들어가는지 봅니다.
    5. 마지막으로 `tests\installer_check.ps1 -OpenCross <새 원본>` 을 돌립니다(아래 '확인 방법').
  - 문자열은 제자리에서 바꿉니다: 한국어 UTF-8이 원래 바이트 안에 들어가야 하고, 넘치면 `!! too long (n > m bytes)` 로 알려 줍니다. 영어 칸이 `…` 로 끝나면 그렇게 시작하는 문자열 하나를 뜻합니다(긴 도움말). 판마다 따로 찾아, 다른 판에서 다른 문자열이 되면 거부합니다(문구가 바뀐 것이니 판마다 더 긴 접두로 행을 나눕니다). 자리표시자(`%s`, `{}`)는 순서대로 남겨야 합니다(끝의 복수형 `s` 는 빼도 됩니다).
  - 문자열을 찾는 곳: 앞에 NUL이 있는 곳. 없으면 16바이트 경계에 있고 앞의 바이트가 글자가 아닌(제어 문자이거나 UTF-8이 아닌) 곳이 하나뿐일 때 그곳(v0.8.4는 도움말 둘을 숫자 상수 바로 뒤에 둡니다).
  - 앞뒤가 빈칸인 조각("Version ")은 OpenCross가 원래 길이 그대로 이어 붙이므로 NUL 대신 빈칸으로 채웁니다.
  - `opencross.ini`·`mod.ini` 의 섹션·키와 같은 문자열은 거부합니다(`$IniNames`).
  - 세이브의 이름 칸이 쓰는 음절 161자(명세의 `glyphs`)는 이전 명세(`build\opencross\opencross_patch.json`, 다른 곳이면 `-GlyphsFrom <json>`)의 것을 그대로 씁니다. 바꾸면 예전 세이브의 이름이 달라지니, 바꿀 일이 없어야 합니다. 처음 빌드할 때는 `oc_exe_patch.py`(v0.8.2 `backup\opencross.exe` 기준, 게임 메뉴 문자열과 이 표만)를 먼저 돌립니다.
  - 이름 입력 화면의 칸·합치기 코드는 `oc_name_kr.py` 의 것(명세의 `name_jamo`)입니다. 명세의 원본이 아닌 판에는 설치기가 넣지 않고 음절 161자의 두 쪽으로 설치합니다.
  - 확인: `powershell -ExecutionPolicy Bypass -File tests\run_route.ps1 settings -TestExe build\opencross\opencross.exe`
- `cc_exe_patch.py`: `build\cc\cc_exe_patch.json`(설치기가 사용자의 `CHRONOCROSS.exe` 에 적용하는 바이트 고침)과 시험용 `build\cc\CHRONOCROSS.exe` 를 만듭니다. 기준 원본은 `backup\CHRONOCROSS.exe` 입니다.
  - 이름 입력표의 음절은 `oc_exe_patch.py` 의 것(OpenCross와 같음)을, 화면의 말은 `text\oc_exe_strings.tsv` 의 번역을 씁니다. 한국어 UTF-8이 원래 바이트 안에 들어가야 합니다.
  - 확인: `python -I tests\cc_name_check.py`(아래 '확인 방법')

자막 영상 3개(오프닝 `a01op`, 엔딩 `b28end`·`final`)는 한 번에 만듭니다.

```powershell
powershell -ExecutionPolicy Bypass -File tools\movie_kr.ps1 -Hashes
powershell -ExecutionPolicy Bypass -File tools\movie_kr.ps1 -AsInstalled
```

- 여섯 언어판을 함께 풀어, 일본어 글 밑의 그림을 그 자리에 글이 없는 다른 언어판으로 되살리고(모든 언어판이 덮은 곳은 주변에서 메움), 한국어 줄(`text\movie_kr.tsv`)을 일본어 줄 자리에 일본어 줄이 나타나고 사라지는 투명도 그대로 얹습니다.
- `tools\movie_kr.cs`(x86): 게임의 `bink2w32.dll` 로 Bink 2를 풀고, 글은 GDI+로 그리고(검은 글자 + 흰 테두리 4px), Windows Media Foundation으로 H.264 High + AAC(원본 소리) mp4를 만듭니다. 색은 OpenCross가 Bink를 그리는 색에 맞춥니다.
- 결과는 `build\movie\<영상>.layers`(그려 둔 한국어 줄)와 보기용 `build\movie\<영상>_jp.mp4` 입니다. 패키지에는 mp4 대신 `.layers` 와 `movie_kr.cs` 가 들어가고, 설치기가 플레이어 PC에서 같은 프로그램(`movie_kr.exe install`)으로 mp4를 만듭니다. 그래서 Noto 글꼴은 빌드하는 PC에만 있으면 됩니다.
- `-Hashes`: 모든 프레임의 해시를 `build\report\kr_<영상>_hashes.csv` 에 적습니다. `-AsInstalled`: 설치기와 같은 방식(`movie.dat` 과 `.layers` 만으로)으로 `build\movie_install\<영상>_jp.mp4` 를 만들고, 모든 프레임이 `-Hashes` 로 만든 것과 같은지 봅니다.
- 설정(연마다 프레임 범위·참조 프레임, 글꼴, 그대로 둘 곳 `keep` = `b28end` 의 서명 Sarah Kid Zeal, 예전 판이 넣어 준 mp4의 해시 `shipped`)은 `tools\movie_kr.json` 에 있습니다.
- `-Preview`: mp4 없이 점검 그림만(`build\report\kr_<영상>_sheet.png` 전후 비교, `kr_<영상>_stanza*.png` 지운 자리: 초록 = 다른 언어판, 빨강 = 메움, 노랑 = 줄). `-Timeline`: 언어별 글자 화소 수(프레임 고르기용).
- 언어판 bk2는 `%TEMP%\chronocross-kr-movie` 에 풀어 둡니다(약 700 MB, 다음 실행에 다시 씁니다. 다 끝나면 지워도 됩니다).
- 0.1.4까지는 오프닝을 RAD Video Tools로 PNG로 풀어 `tools\movie_poem.py`, `tools\movie_encode.ps1` 로 만들었습니다. 지금은 쓰지 않습니다.

배경의 글씨(`build\hd\map\mapbin\<방>.chip2`, 지금은 아르니 촌장 집 `alu_a05i` 의 족자)는 다음으로 만듭니다.

```powershell
powershell -ExecutionPolicy Bypass -File tools\room_kr.ps1
```

- RDE의 HD 배경(`hd.dat` 의 `map/mapbin/<방>.chip2`)은 모든 언어가 같이 쓰는 그림이라, 그림 속 일본어 글씨가 어느 언어에서나 보입니다. `tools\room_kr.cs` 가 방의 배경을 4배로 맞춰 보고(방 `.bin` 의 7번 조각, OpenCross `docs/formats/room.md`), 종이 테두리(`paper`) 안의 먹을 둘레 종이 색으로 메운 뒤, 한국어를 붓글씨(사물놀이체 M: 필압이 보이는 흘림 붓글씨. 동해독도체·덕온공주체·KCC안중근체·조선궁서체 등과 견줘 골랐습니다)로 세로로 쓰고, 같은 HD 타일에 되돌려 넣습니다. 방 안 다른 자리와 함께 쓰는 타일이면 멈춥니다.
- 그대로 둘 곳(`keep`, 윤곽)은 지우지도 쓰지도 않습니다. 족자에서는 확정하지 못한 서명입니다. 지운 자리를 메울 때도 그 안의 먹은 가져다 쓰지 않습니다.
- 글자끼리 겹치지 않게 놓습니다.
  - 음절마다 실제 크기(기울기 포함)를 재서, 앞 음절 아래에 `gap`(기본 4, HD 화소)을 두고 놓습니다.
  - 줄이 `bottom` 을 넘으면 그 줄을 작게 씁니다.
  - `keep`·다른 줄·종이 가장자리에 `margin`(기본 3) 안으로 다가가는 음절은 옆으로 가장 적게 비킵니다. 비킬 자리가 없으면 빌드가 멈춥니다.
- 설정(방, 층, 종이 테두리, 그대로 둘 곳, 글꼴, 줄마다 자리·크기·간격·아랫선·기울기)은 `tools\room_kr.json`, 좌표는 방 좌표 x4(HD 화소)입니다. `-Render <방>` 은 방 전체를 4배로 그립니다(`build\report\room_<방>_full.png`, 고친 `build\hd` 의 그림). 전후 비교: `build\report\room_<방>.png`.
- `make_package` 가 `build\hd\**` 를 모드의 `hd.dat` 패치에 넣고, 설치기가 게임의 `data\hd.dat` 으로 그 `hd.dat` 을 만듭니다. OpenCross만 읽습니다.

RADICAL DREAMERS(`build\rd\radicaldreamers.dat`, `build\rd\rd_exe_patch.json`)는 다음으로 만듭니다. Python 없이 돕니다.

```powershell
powershell -ExecutionPolicy Bypass -File tools\rd_kr.ps1
```

- 원본은 `backup\radicaldreamers.dat`, `backup\RADICALDREAMERS.exe` 입니다. 없으면 게임 폴더에서 가져옵니다(`tools\rd_kr.json` 의 원본 해시와 같을 때만: 패치를 설치했다면 먼저 `제거.bat`).
- `radicaldreamers.dat` 은 그냥 ZIP입니다. 대사는 `translate.txt`(UTF-16LE TSV: 롬 주소, JP, EN, FR, IT, DE, ES 칸), 글꼴은 `ENFONT*.DAT`(TrueType)와 `JPFONT.DAT`(CFF)이고 글꼴은 AES-128-CBC로 암호화돼 있습니다. 키는 exe 안의 시드를 GUID 모양 문자열로 바꿔 SHA-256한 값입니다(shk의 `tools/rdcrypt.py`).
- `tools\rd_kr.cs`(`tools\rd_kr.ps1` 이 .NET Framework의 `csc.exe` 로 컴파일):
  - 시트(`text/rd/rd_*.json`)에는 원문 대신 원문의 해시(`jh`, `eh`)가 있어서, 행 번호·주소·해시가 이 게임의 `translate.txt` 와 모두 맞아야 빌드됩니다. `[NAME]` 개수, `{}`(기울임) 짝, 끝 줄바꿈 모양, 어느 글꼴에도 없는 글자도 검사합니다.
  - 한글은 나눔명조 ExtraBold에서 대사·메뉴에 쓰인 글자만 옮깁니다(크기·기울기는 `tools\rd_kr.json` 의 `fonts`: shk 패치와 같은 값). 암호화 전 글꼴: `build\rd\fonts\*.ttf`.
  - 부제 그림은 일본어판 그림(`nusumenai_JP.png`)의 글자 높이와 자리에 맞춰 그리고, 양쪽 줄표는 그 그림의 것을 그대로 옮깁니다. 전후 비교: `build\report\rd_title.png`.
  - exe는 고칠 문자열의 자리와 원래 문자열을 `tools\rd_kr.json` 의 `exe` 에 적습니다. 빌드는 원래 바이트를 확인한 뒤 `rd_exe_patch.json`(원본·결과 해시와 바이트 고침 목록)을 쓰고, 설치기는 원본 해시가 맞을 때만 그대로 고칩니다. 시험용으로 고친 exe: `build\rd\RADICALDREAMERS.exe`.
  - 한글 이름 입력: `tools\rd_kr.json` 의 `name_entry` 파일(`tools\rd_name_kr.json`)의 exe 고침을 `exe` 에 더하고(같은 규칙: 원래 바이트 확인, 겹치면 멈춤), 그 파일의 `name_chars`(완성형 2,350자, 낱자 51자, 안내 줄의 글자)를 모든 글꼴에 넣습니다. `hero` 가 없어 `[NAME]` 은 그대로 둡니다(있으면 빌드할 때 그 이름으로 바꿈).
  - 개발용: `build\tools\rd_kr.exe unpack <dat> <폴더>`(모두 풀고 글꼴 복호화), `coltest <dat> <JP|EN|...> <고칠 줄.tsv> <새 dat>`(한 칸만 바꿔 보기).
- shk 시트가 새로 나오면 `text/rd/` 에 덮어쓰고 다시 빌드합니다. 시트 자체는 고치지 않습니다(`text/rd/README.md`).
- `tools\rd_name_kr.json` 은 `python -I tools\rd_name_kr.py` 가 만듭니다(원본 exe와 `tools\rd_kr.json` 을 읽음). 이름 입력을 고칠 때만 다시 돌립니다. `--check` 는 지금 파일이 이 스크립트가 만드는 것과 같은지만 봅니다. 고치는 자리와 기계어가 하는 일은 그 스크립트 맨 위에 적었습니다.
- 빌드한 뒤 `python -I tests\rd_name_check.py` 로 이름 입력을 확인합니다(아래 '확인 방법').

설치 파일은 다음으로 만들고, 폴더째 ZIP으로 묶어 [릴리스](https://github.com/kein6587/chronocross-rde-kr/releases)에 올립니다.

```powershell
python -I tools\make_package.py 0.1.10
python -I -c "import shutil; shutil.make_archive(r'build\release\0.1.10\ChronoCrossKorean-0.1.10', 'zip', 'dist', 'ChronoCrossKorean')"
```

- `make_package.py` 는 `tools\make_package.ps1` 을 돌립니다(Python이 없으면 `powershell -ExecutionPolicy Bypass -File tools\make_package.ps1 -Version 0.1.10`). 결과는 `dist\ChronoCrossKorean\`(`설치.bat`, `제거.bat`, `읽어보기.txt`, `라이선스.txt`, `payload\`, 약 14 MB)입니다. `라이선스.txt` 는 패키지에 든 것(코드, 번역, OpenCross 문자열, 글꼴에서 만든 글리프)의 저작권 고지와 라이선스 전문(MIT, OFL 1.1, GPL-3.0)입니다. 50 MB가 넘는 파일은 조각으로 나눠 담습니다.
- 릴리스 ZIP(`build\release\<버전>\ChronoCrossKorean-<버전>.zip`)은 `ChronoCrossKorean` 폴더째 묶습니다. Python의 `zipfile` 은 경로를 `/` 로 나누고 한글 파일 이름에 UTF-8 표시를 붙입니다. 릴리스는 main의 태그 `v<버전>` 으로 만들어 이 ZIP을 올리고, 릴리스 노트에 그 SHA-256을 적습니다.
- 패키지에는 게임 파일이 없습니다. 설치기가 그 PC의 원본으로 만듭니다.

  | 설치기가 만드는 것 | 빌드 결과 | 원본 |
  |---|---|---|
  | `data\lang.dat`(모드에도) | `build\lang.dat` | `backup\lang.dat` |
  | `data\font.dat`(모드에도) | `build\font.dat` | `backup\font.dat` |
  | `data\radicaldreamers.dat` | `build\rd\radicaldreamers.dat` | `backup\radicaldreamers.dat` |
  | 모드의 `hd.dat` | `build\hd\**`(이전 패키지의 `hd.dat` 위에) | 게임의 `data\hd.dat` |
  | 모드의 `ui.dat` | `build\ui\**`(이전 패키지의 `ui.dat` 위에) | 게임의 `data\ui.dat` |
  | 모드의 자막 영상 | `build\movie\<영상>.layers` | 게임의 `data\movie.dat` |

  - `payload\<파일>.krp` 는 `tools\kr_patch.cs` 가 만든 패치입니다. ZIP 멤버마다 원본에서 가져다 쓸 구간과 새 바이트(한국어 글, 한글 글리프와 그 표, 한국어 그림의 화소)를 담습니다. PNG는 필터를 푼 화소로, RADICAL DREAMERS 글꼴(`*FONT*.DAT`)은 복호화해서 견줍니다. 적용할 때 원본 멤버는 크기·CRC-32·SHA-256으로, 만든 멤버는 SHA-256으로 확인합니다.
  - 빌드는 패치마다 원본에 다시 적용해 빌드 결과와 멤버마다 같은지 봅니다(PNG는 화소·헤더·청크·줄 필터가 같고, 압축만 다를 수 있습니다). 텍스트 멤버는 패치의 새 바이트에 든 일본어 글자 수와, 원본과 16바이트 이상 겹치는 조각의 크기를 출력합니다. 지금은 겹치는 조각이 없고, 일본어는 `jp.csv` 의 제어 태그 속 한자 32자뿐입니다. 글꼴(`*.spritefont`)은 원본 글리프의 표 항목을 모두 원본에서 가져다 쓰고, 원본 텍스처와 같은 자리의 화소가 새 바이트에 남는 것은 한 글꼴의 14바이트(7화소) 이하 조각들(모두 13 KB)뿐입니다.
  - 설치기는 `payload\kr_patch.cs` 를 그 PC의 `csc.exe`(.NET Framework)로 컴파일해 씁니다. ZIP 압축은 그 PC의 .NET이 다시 하므로 만든 파일의 해시는 PC마다 다를 수 있습니다. 그래서 설치기는 만든 파일의 해시를 `ChronoCrossKorean_backup\state.json` 에 적어 두고, 다시 설치할 때 그것과 견줍니다(`manifest.json` 의 `made_sha256` 은 빌드한 PC에서 나온 해시).
  - `lang.dat`·`font.dat`·`radicaldreamers.dat` 은 원본의 해시(`manifest.json` 의 `game_originals`)가 맞을 때만 만듭니다. 게임의 `data\hd.dat`·`data\ui.dat` 이 패치가 아는 것과 다르면(게임 업데이트) 모드의 그 파일만 건너뜁니다.
- `-Reuse <이전 배포 패키지 폴더>`(`make_package.py` 는 `--reuse`): `build\` 에 없는 파일(`font.dat`, `opencross_patch.json`, `movie\*.layers` 등)을 이전 패키지에서 가져옵니다(그 `manifest.json` 의 해시로 확인). 패치를 담은 패키지면 그 패치를 원본에 적용해서 씁니다. `build\hd\**`·`build\ui\**` 는 그 `hd.dat`·`ui.dat` 위에 얹습니다(폴더가 비어 있으면 그 파일 그대로. 0.1.5까지의 패키지에는 `ui.dat` 이 없어 `build\ui` 가 있어야 합니다).
- `-GameDir <게임 폴더>`(`--game-dir`): `hd.dat`·`ui.dat` 의 원본(게임의 `data\hd.dat`, `data\ui.dat`)이 있는 곳입니다. 없으면 Steam 폴더에서 찾습니다.
- `radicaldreamers.dat` 은 게임의 `data` 폴더에만 들어가고 OpenCross 모드에는 넣지 않습니다.

## 확인 방법

OpenCross의 루트 스크립트로 창을 뒤에 둔 채 포커스와 소리 없이 화면을 찍습니다. 설치된 패치를 그대로 씁니다.

```powershell
powershell -ExecutionPolicy Bypass -File tests\run_route.ps1 newgame
```

- 결과: `build\octest\shots\*.png` 와 `build\octest\<이름>.log`
  - 저장소가 한글이 든 경로(예: `OneDrive\문서`)에 있으면 OpenCross가 ini에 적힌 그 경로를 열지 못해, `%TEMP%\chronocross-kr-octest` 에서 돌리고 결과를 `build\octest` 로 복사합니다.
- 루트 목록:
  - `newgame`: 진동 기능 화면, 조작 안내, 이름 입력
  - `name`: 한글 이름 입력(자음·모음·받침으로 '한글', 특수문자 쪽), `name_classic`: 클래식 화면(도트 글꼴)의 이름 입력
  - `talk`: 대사(세르주 방의 항아리, 아르니 광장의 마을 사람 두 명)
  - `menu`: 메인 메뉴
  - `ocmenu`: OpenCross 메뉴
  - `battle`: 전투 명령
  - `movie`: 오프닝 자막
  - `ending`: 엔딩 영상 자막(디스크 2의 `b28end`, `final`)
  - `scroll`: 아르니 촌장 집 족자(`alu_a05i`, 세르주를 족자 옆으로 옮겨 찍습니다)
  - `settings`: OpenCross 설정 창(Esc)의 탭 7개. 패치 전 시험용 exe는 `-TestExe <exe>` 로 돌립니다(게임 폴더의 데이터와 모드를 씀)
  - `explore`: 방의 개체 목록
  - `battleend`: 전투 후 화면(회복 질문, 획득 줄)
- 루트 문법은 OpenCross의 [`docs/formats/routes.md`](https://github.com/sp-hy/OpenCross/blob/main/docs/formats/routes.md)를 보세요.

시작할 때의 주의 화면과 로고는 루트로는 찍을 수 없습니다(OpenCross가 루트 실행과 `[Debug] Screenshot` 에서는 건너뜀). 이것은 `tests\boot_shots.ps1` 로 봅니다. 루트 없이 같은 방식(창은 뒤에, 포커스와 소리 없음)으로 켜고, 0.4초마다 창의 내용을 복사하고(창을 앞으로 가져오지 않음) 22초 뒤에 닫습니다. 주의 화면은 일본어 칸에서만 나와서 일본어 칸으로 켭니다.

```powershell
powershell -ExecutionPolicy Bypass -File tests\boot_shots.ps1
```

- 결과: `build\octest\boot\boot_<ms>.png`(바로 앞 장과 다른 장만)와 `build\octest\boot\boot.log`. 로그에 `mods: 1 active mod(s)` 줄이 있어야 모드가 켜진 것입니다.
- `--config` 로 켠 실행은 모드를 꺼서, 이 스크립트와 `run_route.ps1` 은 ini에 `[Debug] ScriptMods=1` 을 넣습니다(OpenCross v0.8.2에서 확인).
- `-TestExe <exe>`·`-GameDir <게임 폴더>` 는 `run_route.ps1` 과 같습니다. `-Seconds <초>`(기본 22), `-Every <ms>`(기본 400).

RADICAL DREAMERS는 `tests\rd_check.ps1` 로 봅니다. RD는 창이 앞에 있을 때의 실제 키 입력만 받아서(창에 보낸 키 메시지는 무시), 이 스크립트는 단계를 도는 동안 게임 창을 앞으로 가져옵니다. 창이 화면 전체를 덮습니다.

```powershell
powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 start
powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 steps "wait:20;shot:opening;key:enter*4;wait:2;shot:name"
powershell -ExecutionPolicy Bypass -File tests\rd_check.ps1 stop
```

- `start`: 런처(없으면 Steam으로 켬)에서 키(↓, Enter)로 RADICAL DREAMERS 버튼을 누릅니다. 2026-12-04에는 런처가 이 키를 받지 않아 CHRONO CROSS가 켜졌습니다. 그럴 때는 CHRONO CROSS를 닫고 런처의 RADICAL DREAMERS 버튼을 마우스로 누른 뒤 `steps` 를 씁니다(`stop` 은 `start` 가 남긴 `build\rdtest\state.json` 으로 파일을 되돌립니다). `RADICALDREAMERS.exe` 를 바로 켜면 Steam을 거쳐 런처가 뜹니다. `-Dat <dat>`·`-Exe <exe>` 는 시험용 파일을 게임 폴더에 넣습니다.
- `steps`: `wait:<초>`, `key:<키>[*횟수]`, `hold:<키>*<ms>`, `shot:<이름>`(`build\rdtest\shots\<이름>.png`). 키: `enter`, `space`, `esc`, `backspace`, 방향키, `i`(메뉴) 등.
- `stop`: RD와 런처를 닫고 `config.ini`, `save.dat`, 시험용으로 바꾼 파일을 되돌립니다. RD는 닫힐 때 `save.dat`(ZIP) 안에 `rd_save.dat` 을 더합니다.
- 흐름: 오프닝(약 20초) → Enter 몇 번 → 조작 안내 → 이름 입력(Space로 결정) → 대사. 선택지는 ↑↓ 와 Enter, 게임 안 메뉴는 I.

RADICAL DREAMERS의 한글 이름 입력은 `tests\rd_name_check.py` 로 봅니다. 게임을 켜지 않고, 고친 exe(`build\rd\RADICALDREAMERS.exe`)와 원본(`backup\RADICALDREAMERS.exe`)의 기계어를 x86 에뮬레이터(`tests\x86emu.py`)로 돌립니다. 대사는 찍지 않습니다(수와 주소만). 10초쯤 걸립니다.

```powershell
python -I tests\rd_name_check.py
```

- 글자 해석(`0041E040`): 코드 65,536개를 원본과 견줘 달라진 것이 음절 코드와 새 자료를 둔 자리뿐인지, 음절·낱자를 바로 읽는지
- 글자표 칸(`00424420`), 줄 이름(커서가 건너뛰는지), 안내 줄: 언어 5는 자모 글자표, 다른 언어는 원본과 같은지
- 글자 합치기: 정해 둔 입력들, 초성×중성(×종성) 11,172가지, 무작위 입력 3,000개를 모델과 견주고, 롬이 쓸 곳 말고는 쓰지 않는지
- 기본 이름과 첫 커서 자리, 빈 이름일 때의 회색 이름, 글자표 글꼴 폭, 대사의 `[NAME]`(`0041F8D0` 에 정한 이름을 넣어 돌림)
- 만든 글꼴에 이름 입력으로 만들 수 있는 글자가 모두 있는지, `translate.txt` 의 `[NAME]` 수

OpenCross의 자음·모음 이름 입력은 `tests\oc_name_check.py` 로 봅니다. 게임을 켜지 않고, 고친 `opencross.exe` 를 Windows가 게임을 켤 때처럼 메모리에 올린 뒤(코드는 하나도 돌리지 않는 `DONT_RESOLVE_DLL_REFERENCES`) 이름 입력의 함수들(쪽 만들기, `NameEntry::press`, 게임의 키가 들어오는 `NameEntry::update`, 칸 그리기)만 불러 봅니다. 몇 초 걸립니다.

```powershell
python -I tests\oc_name_check.py backup\opencross_0.8.4.exe build\opencross\opencross_0.8.4.exe
```

- 쪽: 고친 코드가 만드는 두 쪽이 `oc_name_kr.py` 의 배치와 같은지, 세이브의 이름 칸이 쓰는 음절 161자가 그대로인지
- 이름표와 색: 칸을 그릴 때 자음·모음·받침 이름표가 제자리에 한 번씩, 커서가 있는 묶음만 켜진 색으로 그려지는지
- 커서 이동: 글자판과 버튼 사이를 무작위로 옮긴 80,000번을 게임 규칙(ㄱ～ㅎ 쪽의 마지막 줄만 다름)과 견줌. 컴파일러가 `press` 의 일부를 `update` 안에 복사해 두었으므로 두 길로 모두 넣어 봅니다
- 글꼴: 일본어 슬롯 글꼴 6개에 두 쪽의 글자가 모두 있는지(기본은 `build\font.dat`, 다른 것은 `--font`)
- 합치기: 초성×중성×종성 11,172가지와 겹모음·겹받침을 칸을 하나씩 눌러(이름의 첫 칸과 마지막 칸에서)
- 무작위 키(칸, 지우기, 커서 이동) 48,000번을 따로 짠 규칙과 견주고, 원본 exe도 게임 원래 규칙과 견줌(점검 자체가 맞는지)
- 고친 바이트가 이 고침, 표, 패치의 다른 고침 자리뿐인지

여러 인자를 이어 주면(원본, 결과, 원본, 결과 …) 판마다 봅니다. 화면은 OpenCross 화면 점검의 `name` 루트로 봅니다(위).

크로노 크로스 공식 실행 파일의 한글 이름 입력은 `tests\cc_name_check.py` 로 봅니다. 게임을 켜지 않고, 고친 exe(`build\cc\CHRONOCROSS.exe`)와 원본(`backup\CHRONOCROSS.exe`)의 기계어를 같은 에뮬레이터로 돌립니다. 몇 초 걸립니다.

```powershell
python -I tests\cc_name_check.py --font "<게임 폴더>\data\font.dat"
```

- 이름 입력 칸(`00420C17`: 칸 번호 → 게임 글꼴 코드 → 표의 글자): 칸 번호 0~511을 원본과 견줘, 표를 읽는 칸 282개 중 바뀐 것이 가나 두 쪽의 161칸뿐이고 각각 정한 음절인지(원래는 가나인지)
- 화면의 말 6개(안내, 쪽 이름, 버튼), 고친 exe가 원본에 명세의 바이트 고침만 더한 것인지(고친 바이트가 표 항목과 말 자리뿐), 해시
- OpenCross 명세(`opencross_patch.json`, 기본은 패키지의 것)와 같은 코드·음절인지, `--font` 의 일본어 슬롯 글꼴(`kb`, `kt`, `ik`)에 모든 글자가 있는지(기본은 `build\font.dat`. 한국어 `font.dat` 이면 됩니다)

설치기는 `tests\installer_check.ps1` 로 봅니다. 게임 폴더가 아니라 임시 폴더에 만든 가짜 게임 폴더(원본 파일은 `backup\`, `data\hd.dat`·`data\ui.dat` 은 게임의 그 파일에서 패치가 읽는 멤버만 옮긴 것)에서 패키지의 설치기를 돌리고, 결과를 파일 해시로 확인합니다. 게임 폴더는 읽기만 합니다. 플레이어의 런처 설정도 건드리지 않습니다(설치기 사본이 가짜 문서 폴더의 `config.ini` 를 씀).

```powershell
powershell -ExecutionPolicy Bypass -File tests\installer_check.ps1
powershell -ExecutionPolicy Bypass -File tests\installer_check.ps1 -From <이전 배포 패키지 폴더>
powershell -ExecutionPolicy Bypass -File tests\installer_check.ps1 -OpenCross <고치지 않은 opencross.exe>
powershell -ExecutionPolicy Bypass -File tests\installer_check.ps1 -Movies
```

- 기본: 설치(`-NoMovie`: 만든 파일이 빌드할 때 만든 것과 같은지, `state.json` 에 적혔는지), 다시 설치(다시 쓰는 파일이 없는지), `CHRONOCROSS.exe`(명세대로 고치고 원본을 보관하는지, 예전 판이 고친 exe는 보관한 원본에서 다시 고치는지, 모르는 exe(게임 업데이트)는 그대로 두고 아무것도 쓰지 않는지), 게임의 `hd.dat`·`ui.dat` 이 다를 때 모드의 그 파일만 건너뛰는지, 영상을 만들 수 없을 때(`bink2w32.dll`·`movie.dat` 이 없거나 다른 파일일 때) 그 단계만 건너뛰는지, 제거(원본 해시로 되돌아가는지, 설정이 돌아가는지), 원본도 패치본도 아닌 `lang.dat` 이 있고 백업이 없을 때 아무것도 쓰지 않고 멈추는지.
- `-GameDir <게임 폴더>`: `hd.dat`·`ui.dat`(과 `-Movies` 의 `movie.dat`·`bink2w32.dll`)을 읽을 게임 폴더. 없으면 Steam 폴더에서 찾고, 게임이 없으면 `hd.dat`·`ui.dat` 없이 봅니다.
- `-From`: 이전 패키지를 먼저 설치하고 그 위에 갱신합니다(예전 판의 영상을 그대로 두는지, `RDLangKR` 줄을 지우는지).
- `-OpenCross <exe>`: 기본 점검은 `opencross.exe` 자리에 RD exe를 둡니다. 그 안에서는 패치가 바꿀 문자열을 거의 찾지 못해(1곳), 진짜 OpenCross를 고친 결과는 보지 못합니다. 고치지 않은 진짜 `opencross.exe`(사양의 `known` 에 있는 판, 또는 새로 나온 OpenCross)를 주면 그 exe로 봅니다.
  - 고친 결과가 패키지의 `Patch-OpenCross`(설치기에서 꺼낸 함수)가 메모리에서 만드는 것과 같은지 봅니다.
  - 원본을 `opencross_<해시 8자리>.exe` 로 보관하고 `state.json` 에 적는지, 다시 설치해도 다시 쓰지 않는지, 제거하면 되돌리는지도 봅니다.
  - OpenCross가 스스로 업데이트한 경우도 봅니다. `opencross.exe` 를 처음 보는 빌드로 바꾸고(그 exe의 PE 시각만 바꾼 것) 다시 설치하면, 그 빌드를 고치고 보관하는지 확인합니다.
  - OpenCross 새 판이 나오면 이것으로 먼저 봅니다. GitHub 릴리스의 SHA-256으로 확인한 exe를 쓰고, 실행하지는 않습니다.
- `-Movies`: 게임의 `data\movie.dat` 으로 영상을 실제로 만듭니다(몇 분). 다시 설치하면 그대로 두는지, 하나를 지우면 같은 그림과 소리로 다시 만드는지도 봅니다(mp4에 적히는 만든 시각은 빼고 견줍니다).
- `-Keep`: 끝난 뒤 가짜 게임 폴더(`%TEMP%\ChronoCrossKorean_installer_check`)를 지우지 않습니다.

텍스트는 `tools\text_check.py` 로 봅니다.

```powershell
python -I tools\text_check.py --rd
```

- 만든 글(`build\lang\*`)을 일본어 원문(`orig\lang\*`)과 줄마다 견줍니다: 태그와 그 순서, 줄·쪽 바꿈, 대사 끝, 화자 줄, 선택지, 남은 일본어, 낱말 빈칸, 표 칸의 줄 수·들여쓰기. 일본어 슬롯 글꼴 6개에 없는 글자도 찾습니다(`build\font.dat`, 다른 파일은 `--font <font.dat>`).
- `--rd`: RADICAL DREAMERS의 한국어 칸을 영어 칸의 모양(두 행이 한 줄로 이어지는 곳의 빈칸, 들여쓰기, 선택지 표시, 기울임)과 견주고, 만든 글꼴(`build\rd\fonts`)에 없는 글자를 찾습니다. `[NAME]` 바로 뒤에 이름의 받침에 따라 모양이 바뀌는 조사(은·는, 이·가, 을·를, 이라고·라고 등)가 있어도 문제로 셉니다(괜찮은 것: 의, 도, 만, 에게, 한테, 처럼 등).
- 문제가 있으면 종료 코드 1입니다. 일부러 다른 것(말투 칸, 일본어 칸보다 넓은 한국어 등)은 세기만 합니다. 목록: `build\report\text_check.tsv`(`--all` 이면 세기만 한 것도).

## 크레딧

- **한국어 번역:** [hospi0 / chronocross-kr-patch](https://github.com/hospi0/chronocross-kr-patch)(PS1 일본판 한글 패치). 이 저장소의 번역문은 PC 전용 UI와 엔딩 영상의 글을 빼면 모두 그 작업에서 왔습니다(족자의 글도 그 대사의 번역). 번역 표는 이 저장소에 넣지 않고 하위 모듈 `hospi0/`(커밋 `3653125`, v0.91)로 가리킵니다.
- **RADICAL DREAMERS 한국어 번역:** [shk-game-kr-translation / chronocross-kr](https://github.com/shk-game-kr-translation/chronocross-kr) v0.1.6의 번역 시트(`text/rd/`, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)). 글꼴 암호를 푸는 방법(`tools/rdcrypt.py`)과 한글 글꼴 크기 값도 그 저장소(도구는 MIT)를 따랐습니다. 이 패치가 빌드할 때 바꾸는 것은 첫 화면 줄의 가운데 정렬 빈칸, `text/rd_fix.json` 의 28곳(화면 모양이 어긋나는 9곳, 본편과 다르게 옮긴 이름 16곳, `[NAME]` 뒤의 조사 3곳)뿐입니다(`[NAME]` 은 그대로 두고 게임이 이름 입력에서 정한 이름을 넣습니다. 0.1.6까지는 빌드할 때 세르주로 바꿈).
- **OpenCross:** [sp-hy / OpenCross](https://github.com/sp-hy/OpenCross)(GPL-3.0). 이 저장소는 OpenCross 코드와 실행 파일을 포함하지 않습니다. 설치기가 사용자 PC의 `opencross.exe` 를 직접 고칩니다.
- **글꼴:**
  - [나눔스퀘어라운드](https://hangeul.naver.com/fonts/search?f=nanum#)(네이버)
  - [Neo둥근모](https://github.com/neodgm/neodgm)(OFL)
  - [Noto Sans/Serif KR](https://fonts.google.com/noto)(OFL)
  - [사물놀이체](https://callifont.com/product/samulnori/)(캘리폰트): 족자의 글씨를 그리는 데만 썼고, 폰트 파일은 배포하지 않습니다.
  - [나눔명조](https://hangeul.naver.com/fonts/search?f=nanum#)(네이버, OFL): RADICAL DREAMERS 글꼴의 한글과 타이틀 부제
- **원작:** CHRONO CROSS © 1999 SQUARE / THE RADICAL DREAMERS EDITION © 2022 SQUARE ENIX. 이 저장소에는 게임 파일과 원문 대사가 없습니다(`LICENSE`).
