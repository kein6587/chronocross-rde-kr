# RADICAL DREAMERS 번역 시트

`rd_000.json` ~ `rd_030.json` 은 [shk-game-kr-translation/chronocross-kr](https://github.com/shk-game-kr-translation/chronocross-kr)의
`20_source/trans/rd/` 사본입니다(그 저장소의 v0.1.6, 2026-11-03에 올라온 main을 2026-12-03에 받음). 고치지 않았습니다.

## 라이선스

- [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) · Copyright (c) 2026 shk-game-kr-translation
- 출처를 밝혀야 하고, 영리 목적으로 쓸 수 없고, 고친 것도 같은 라이선스로만 배포할 수 있습니다.
- 시트는 고치지 않습니다. 이 패치가 빌드할 때 바꾸는 것은 아래 둘이고, 나머지 글은 그대로 `translate.txt` 의 일본어
  칸에 들어갑니다(0.1.4까지는 영어 칸). 그러니 이 패치의 `radicaldreamers.dat` 안 한국어도 CC BY-NC-SA 4.0입니다.
  - 첫 화면(`0x000092`) 줄의 앞 빈칸 수: 줄의 가운데가 영어 줄의 가운데와 같아지게, 만든 글꼴의 글자 폭으로 다시
    셉니다(`tools/rd_kr.json` 의 `centre`)
  - `text/rd_fix.json` 의 28곳. 곳마다 시트의 글(`from`), 고친 글(`to`), 까닭(`why`)을 적습니다.
    - 화면 모양이 어긋나는 9곳: 들여쓰기 5곳, 다음 행과 붙는 말줄임표 2곳, 글꼴에 없는 전각 빈칸 2곳
    - 본편과 다르게 옮긴 이름 16곳: 본편(hospi0 번역)의 이름을 따릅니다. 자코츠 대령 5곳(시트는 사골 대좌·바이퍼
      장군, 그를 부르는 장군님), 일란자 11곳(시트는 일란저)
    - `[NAME]` 바로 뒤의 조사 3곳(은 2곳, 이라고 1곳): 이름의 받침에 따라 모양이 바뀌지 않는 꼴로 고칩니다
- `[NAME]` 은 그대로 둡니다. 게임이 이름 입력 화면에서 정한 이름(기본 세르주, `tools/rd_name_kr.json`)을 넣습니다.
  0.1.6까지는 빌드할 때 세르주로 바꿔 넣었습니다(`tools/rd_kr.json` 의 `hero`).

## 형식

행마다:

- `i`: `translate.txt` 의 행 번호(0부터), `addr`: 롬 주소(`translate.txt` 의 Address 칸)
- `jh`, `eh`: 원래 일본어·영어 칸의 SHA-1(UTF-8) 앞 12자리. 시트에는 게임 원문이 없습니다.
- `ko`: 한국어. `{}` 기울임, `•` 선택지, `[NAME]` 주인공 이름, 앞뒤 빈칸·줄바꿈은 영어 칸의 모양을 따릅니다.
- `status`(draft/reviewed), `note`

`tools\rd_kr.ps1` 은 행 번호·주소·해시가 게임의 `translate.txt` 와 모두 맞을 때만 빌드합니다.

## 새 판으로 바꾸기

그 저장소의 같은 파일들을 여기에 덮어쓰고 `tools\rd_kr.ps1` 을 돌립니다. 게임 원문과 해시가 맞지 않는 행이 있으면
빌드가 멈춥니다. 위의 받은 날짜·판도 고쳐 둡니다.

`text/rd_fix.json` 의 `from` 이 그 행의 한국어에 정확히 한 번 있지 않으면(새 판에서 그 곳이 고쳐졌거나 바뀌었으면)
빌드가 멈춥니다. 새 판을 보고 그 항목을 지우거나 고칩니다.

새 판의 `[NAME]` 바로 뒤에 이름의 받침에 따라 모양이 바뀌는 조사(은·는, 이·가, 을·를 등)가 있으면
`python -I tools\text_check.py --rd` 가 문제로 알려 줍니다. 그 곳을 `text/rd_fix.json` 에 더합니다.
