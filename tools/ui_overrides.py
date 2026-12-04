# -*- coding: utf-8 -*-
"""Hand-made Korean for the PC-only table cells hospi0's PS1 tables don't cover -> text/override.tsv.
Terms follow hospi0 (근력·정확·민첩·내구력·항마·매입·단조·분해·스톡·선천 속성·마요네·사일러스·러키댄).
'⏎' = a line break in the cell's own style (cc_text.py converts it).

  python -I tools/ui_overrides.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLORS = {'緑': '초록', '白': '하양', '黒': '검정', '赤': '빨강', '黄': '노랑', '青': '파랑'}

T = {
    'sysmes.txt': {
        '0x0000BB': '마요네의 배두렁이',
        '0x1A011E': '전투 불능 회복⏎+ＨＰ 전부 회복',
        '0x1A01A8': '에어리얼과 쇼크⏎노이즈의 연계기',
        '0x1A0352': '강인한 사일러스에게서⏎필살기를 이어받았다',
    },
    'keyitem.txt': {
        '54': '몸에 지니고 식물을 조사하면⏎식물 열매가 달라붙는⏎효능이 있다고 한다.',
        '186': '플레이 속도를 조절⏎{ButtonFast}      ：빨리 감기⏎{ButtonSlow}      ：느리게 재생',
    },
    'waa_spec.txt': dict({str(k): '단조 첨가물⏎　몬스터의 눈알⏎　' for k in range(69, 94, 3)},
                         **{'561': '마요네의⏎보들보들 배두렁이⏎머리에 쓰는 용'}),
    'shopmenu.txt': {
        # one PC cell = several PS1 strings: joined line by line they got more lines than the Japanese cell has
        '0x801DF438': '남은 엘리먼트는 왼쪽⏎인원에게 배치되어 있어요', '0x801DF470': '누구의 그리드에서⏎빼서 팔까요?',
        '0x801DF4A4': '감사합니다! 또 오세요!', '0x801DF744': '감사합니다! 또 오세요!',
        '0x801DF668': '필요한 Lv만큼 선택 완료',
        '0x801DF760': '남은Ｌｖ　　　　　　　　필요',  # the number goes into the gap, as in the Japanese cell
        '0x801DF4D5': '어느 엘리먼트를⏎살까요?', '0x801DF4D6': '몇 개⏎살까요?',
        '0x801DF4E5': '어느 엘리먼트를⏎팔까요?', '0x801DF4E6': '몇 개⏎팔까요?',
        '0x801DF583': '적아군·단일', '0x801DF58B': '적아군·전체',
        '0x801DF5A9': '(선천 속성색 초록만)', '0x801DF5B5': '(선천 속성색 하양만)', '0x801DF5C1': '(선천 속성색 검정만)',
        '0x801DF5CD': '(선천 속성색 빨강만)', '0x801DF5D9': '(선천 속성색 노랑만)', '0x801DF5E5': '(선천 속성색 파랑만)',
        '0x801DF6A0': '교환할 엘리먼트를⏎스톡에서 골라⏎주세요.',
        '0x801DF6DC': '어서 와!⏎필요 없는 엘리먼트와⏎바꿔 줄게!',
        '0x801DF6EC': '어느 물건과 바꿀까요?',
        '0x801DF72D': '엘리먼트 전색',
        '0x801DF77D': '엘리먼트 초록 한정', '0x801DF77E': '엘리먼트 하양 한정', '0x801DF77F': '엘리먼트 검정 한정',
        '0x801DF780': '엘리먼트 빨강 한정', '0x801DF781': '엘리먼트 노랑 한정', '0x801DF782': '엘리먼트 파랑 한정',
        '0x801DF835': '무엇을 단조할까요?', '0x801DF836': '어느 무기를⏎단조할까요?',
        '0x801DF837': '어느 방어구를⏎단조할까요?', '0x801DF838': '어느 액세서리를⏎단조할까요?',
        '0x801DF845': '무엇을 분해할까요?', '0x801DF846': '어느 무기를⏎분해할까요?',
        '0x801DF847': '어느 방어구를⏎분해할까요?', '0x801DF848': '어느 액세서리를⏎분해할까요?',
        '0x801DF855': '무엇을 팔까요?', '0x801DF856': '어느 무기를⏎팔까요?',
        '0x801DF857': '어느 방어구를⏎팔까요?', '0x801DF858': '어느 액세서리를⏎팔까요?',
        '0x801DF859': '몇 개 팔까요?',
        '0x801DF892': '어느 무기를⏎만들까요?', '0x801DF893': '어느 방어구를⏎만들까요?', '0x801DF894': '어느 액세서리를⏎만들까요?',
        '0x801DF8FD': '그 무기를 만들기에는⏎소재가 모자라요.', '0x801DF8FE': '그 방어구를 만들기에는⏎소재가 모자라요.',
        '0x801DF8FF': '그걸 만들기에는⏎소재가 모자라요.',
        '0x801DF92D': '자, 하나 완성!⏎고맙습니다.',
        '0x801DF95C': '분해해도 될까요?⏎　　예　　⏎　　아니오',
        '0x801DF985': '장비 중인 것은⏎분해할 수 없어요',
        '0x801DF9E5': '장비 중인 것은⏎매입할 수 없어요.',
        '0x801DFB0C': '분해 후 소재 수／소지 수',
    },
    'menutest.txt': {
        '0x801F27A0': '로 엘리먼트를 모두 해제', '0x801F27B0': '로 액세서리를 모두 해제',
        # (as in shopmenu.txt: one line in the Japanese cell, two from the PS1 strings; 0x801F2E08 kept a stray 'い')
        '0x801F2E08': '파일을 선택해 주세요', '0x801F4C08': '왼쪽 스틱 기울기 각도',
        '0x801F4E00': '시점 변경(타겟 선택 시)', '0x801e8e18': '커스텀 윈도우',
        '0x801F29CB': '적아군·단일', '0x801F29D3': '적아군·전체',
        '0x801F2BE0': '파일을 저장합니다', '0x801F2C18': '파일을 불러옵니다',
        '0x801F2CA4': '사용할 슬롯을 선택해 주세요',
        '0x801F2CDC': '슬롯１', '0x801F2CF8': '슬롯２',
        '0x801F2D14': '슬롯１을 확인하고 있습니다', '0x801F2D30': '슬롯２를 확인하고 있습니다',
        '0x801F2ECD': '슬롯１에 저장하고 있습니다', '0x801F2ECE': '슬롯２에 저장하고 있습니다',
        '0x801F2FA4': '슬롯１에서 불러오고 있습니다', '0x801F2FC0': '슬롯２에서 불러오고 있습니다',
        '0x801F2FF0': '슬롯１의 저장 데이터가 손상되었습니다.', '0x801F300C': '슬롯２의 저장 데이터가 손상되었습니다.',
        '0x801F307C': '슬롯１의 저장 데이터가 손상되었습니다.', '0x801F3098': '슬롯２의 저장 데이터가 손상되었습니다.',
        '0x801F3115': '슬롯１ 저장에 실패했습니다. 다시 시도해 주세요.',
        '0x801F3116': '슬롯２ 저장에 실패했습니다. 다시 시도해 주세요.',
        '0x801F3149': '슬롯１ 불러오기에 실패했습니다. 다시 시도해 주세요.',
        '0x801F314A': '슬롯２ 불러오기에 실패했습니다. 다시 시도해 주세요.',
        '0x801F3161': '슬롯１의 저장 데이터가 손상되었습니다.', '0x801F3162': '슬롯２의 저장 데이터가 손상되었습니다.',
        '0x801F3181': '슬롯１에 저장 데이터가 없습니다', '0x801F3182': '슬롯２에 저장 데이터가 없습니다',
        '0x801F4B54': '컨트롤러', '0x801F4B8A': '진동 기능',
        '0x801F4C86': '오른쪽 스틱 기울기 각도',
        '0x801F4C98': '필드 조작 버튼 할당', '0x801F4D94': '전투 조작 버튼 할당',
        '0x801F4E6C': '({Button1} 버튼과 같은 기능)', '0x801F4E7E': '({Button2} 버튼과 같은 기능)',
    },
    'memmenu.txt': {
        '5': '교대할 멤버를⏎선택해 주세요',
        '6': '파티 멤버를⏎선택해 주세요',
    },
    'ome.txt': {
        '42': '격투가⏎２３세♀ 술집 주인⏎출신：가르도브⏎신장：１６５ｃｍ⏎체중：５４Ｋｇ⏎체격：근육질⏎주손：왼손',
    },
    'cmnmes.txt': {
        '先天属性': '선천 속성', '腕力': '근력', '正確さ': '정확', '魔力': '마력', '耐久力': '내구력', '身軽さ': '민첩',
        '抗魔': '항마', 'スタミナ回復力': '스태미나 회복력', '攻撃力': '공격력', '命中率': '명중률', '防御力': '방어력',
        '回避率': '회피율', '魔法攻撃': '마법 공격', '魔法防御': '마법 방어', 'セーブ': '저장', 'ロード': '불러오기',
        '左右：回転': '{ButtonLeft}{ButtonRight}：회전', 'エレメント': '엘리먼트', '防御': '방어', '逃走': '도주',
        '獲得': '획득', '買う': '사기', '売る': '팔기', '鍛造': '단조', '分解': '분해', '下取り': '매입', '武器': '무기',
        '防具': '방어구', 'アクセサリー': '액세서리', 'ハッピーダン': '해피댄', 'バイブレーション機能': '진동 기능',
        # empty JP cells OpenCross looks up by this key (battle status plates, bestiary weaknesses, target captions):
        # an empty cell shows the Japanese key itself
        '毒': '독', 'やけど': '화상', 'ねんざ': '염좌', '風邪': '감기', '臆病': '공포', '過労': '과로', '睡眠': '수면',
        '暗闇': '암흑', '呪い': '저주', '混乱': '혼란', 'めまい': '현기증', '凍結': '동결',
        '敵・味方全体': '적·아군 전체', '味方全体': '아군 전체', '敵全体': '적 전체',
    },
    'error.txt': {
        '0': 'CoInitializeEx 초기화 오류', '1': 'D3D11 초기화 오류', '2': '메인 프로그램을 불러오지 못했습니다.',
        '3': 'FX 파일을 컴파일할 수 없습니다. ⏎FX 파일이 있는 폴더에서 이 실행 파일을 실행해 주세요.',
        '4': '글꼴 파일을 읽지 못했습니다.', '5': '이 프로그램은 다음 문제 때문에 제대로 동작하지 않을 수 있습니다.',
        '6': '메모리 용량이 부족합니다.', '7': 'CPU 사양이 부족합니다.', '8': 'GPU 사양이 부족합니다.',
        '9': 'VRAM 용량이 부족합니다.', '2000': '경고',
    },
    'ui_configmenu.txt': {
        '1': '게임 종료', '2': '게임을 종료하고 런처 화면으로 돌아갑니다', '3': '게임을 종료할까요?',
        '6': '오디오', '7': '오디오 설정을 바꿉니다', '8': '그래픽', '9': '그래픽 설정을 바꿉니다',
        '10': '마스터 볼륨', '11': '마스터 볼륨을 바꿉니다', '12': 'BGM 볼륨 ', '13': 'BGM 볼륨을 바꿉니다',
        '14': '효과음 볼륨', '15': '효과음 볼륨을 바꿉니다', '16': '해상도', '17': '표시 해상도를 바꿉니다',
        '18': '화면 모드', '19': '화면 모드를 바꿉니다', '21': '전체 화면', '22': '테두리 없는 창',
        '23': '밝기 ', '24': '밝기를 바꿉니다', '25': '이방성 필터링', '26': '텍스처 이방성 필터링 설정을 바꿉니다',
        '32': '안티에일리어싱', '33': '안티에일리어싱 설정을 바꿉니다',
        '38': '안티에일리어싱(Post Filter)', '39': '안티에일리어싱(Post Filter) 설정을 바꿉니다',
        '41': 'SMAA 낮음', '42': 'SMAA 중간', '43': 'SMAA 높음', '44': 'SMAA 최고',
        '45': '키보드', '46': '키보드 키 설정을 바꿉니다', '47': '컨트롤러', '48': '컨트롤러 키 설정을 바꿉니다',
        '49': '설정할 기능을 고른 뒤 할당할 키를 입력해 주세요', '50': '키 설정 1', '51': '키 설정 2',
        '52': '할당할 키를 입력해 주세요', '53': '이동 위', '54': '이동 아래', '55': '이동 왼쪽', '56': '이동 오른쪽',
        '60': '메뉴／시점 변경', '62': '조작 캐릭터 변경(오른쪽)', '63': '조작 캐릭터 변경(왼쪽)',
        '64': '기본 설정', '65': '기본 설정으로 되돌릴까요?', '67': '게임으로 돌아가기', '68': '키보드 키 바인딩',
        '69': '화면 유형', '70': '화면 유형을 바꿉니다', '74': '전체', '75': '확대', '76': '확대 비율',
        '77': '확대 비율을 바꿉니다', '78': '변경', '79': '키 설정 중', '80': '변경 내용을 적용할까요?',
        '81': 'ESC 메뉴', '82': '키 바인딩', '83': '키보드와 컨트롤러 키 설정을 바꿉니다',
        '84': '선택지·커서 이동 위', '85': '선택지·커서 이동 아래', '86': '커서 이동 왼쪽', '87': '커서 이동 오른쪽',
        '90': '자동 텍스트', '91': '메뉴 표시', '92': '메뉴 안 사운드 설정 변경(왼쪽)', '93': '메뉴 안 사운드 설정 변경(오른쪽)',
        '94': '컨트롤러1', '95': '컨트롤러2',
    },
    'ui_pausemenu.txt': {'1': '진동 기능', '2': '월드 이름 표시'},
}


# Message lines the 2022 PC release reworded (mostly toned-down gendered lines, button icons and name tags in place of
# literal text), so hospi0's Korean is adjusted to the PC wording. Values are in the CSV's own form ('\n' = two characters).
_KID_IN = (r'{KID%}\n「뭐, 당연하지?{wait(10)}\n　그래야지.{bpage}\n　저기 영감 말로는\n　{VIPER%}의 저택은\n'
           r'　꽤 크다더군…….{bpage}\n　뭐, 그만큼 들어가기도\n　쉽다는 뜻이지만 말이야!{bpage}\n　아마 들어가는 길은\n'
           r'　몇 가지 있을 거야.\n　신중하게 고르지 않으면\n　목숨이 달아난다고.{mend}\n')
_KID_WHY = (r'{KID%}\n「뭐야, 쫄았냐?\n　쓸데없는 소리 마.{bpage}\n　１０년 전 무슨 일이 있었고,\n　지금 무슨 일이 벌어지는지,\n'
            r'　확실히 하지 않아도\n　괜찮냐?{bpage}\n　단서는\n　아카시아 용기사단…….{bpage}\n　그리고 그걸 이끄는\n'
            r'　{VIPER%} 대령,\n　그놈들뿐이라고.{bpage}\n　아카시아 용기사단을\n　알아보려면\n　{VIPER%} 그 작자의 저택에\n'
            r'　잠입하는 수밖에 없어.{bpage}\n')
M = {
    ('jp.csv', '27', '50'): r'우나\n「{SERGE%} 형!\n　들었어, 나.{bpage}\n　{LEENA%} 누나랑 한 약속,\n　펑크 냈다며?{wait(20)}\n'
                            r'　대단한데, 역시\n　{SERGE%} 형!{bpage}\n　하지만 그 정도로\n　강하게 나가야지,\n　역시!!{wait(20)}\n　응!{mend}\n',
    ('jp.csv', '27', '51'): r'우나\n「여기서만 하는 얘긴데,\n　누나가 툭하면 때려서\n　나 아주 죽겠어.{bpage}\n　이번엔 {SERGE%} 형이\n'
                            r'　따끔하게 혼을 내서\n　좀 더 상냥해지라고\n　말해 줘!{bpage}\n　나는 확실히\n　응원할 테니까.{wait(20)}\n'
                            r'　남몰래, 조용히,\n　착실하게…….{mend}\n',
    ('jp.csv', '45', '28'): r'호오, 그러고 보니 너는\n어릴 적에 새끼 고양이가 곁에\n오기만 해도 불이 붙은 듯이\n울음을 터뜨리곤 했었지……{bpage}\n'
                            r'기억 안 나느냐? 어릴 적에\n표범 도깨비에게 습격당했지?{wait(20)}\n그때 일이 한동안 마음에서\n'
                            r'지워지지 않았던 게로구나.{bpage}\n뭐, 지금은 아무렇지 않게 된\n모양이니 다행이로구나.{wait(20)}\n'
                            r'새끼 고양이를 보고 도망치다간\n한 사람 몫은 못 하지, 히히.{mend}\n',
    ('jp.csv', '78', '65'): _KID_IN, ('jp.csv', '78', '68'): _KID_IN, ('jp.csv', '78', '71'): _KID_IN,
    ('jp.csv', '78', '66'): _KID_WHY + _KID_IN.split(r'{bpage}\n', 1)[1].replace(r'　저기 영감 말로는\n　{VIPER%}의 저택은', r'　저기 영감 말로는\n　그 저택은'),
    ('jp.csv', '78', '69'): _KID_WHY + _KID_IN.split(r'{bpage}\n', 1)[1].replace(r'　저기 영감 말로는\n　{VIPER%}의 저택은', r'　저기 영감 말로는\n　그 저택은'),
    ('jp.csv', '78', '72'): _KID_WHY + r'　자, 가자고,\n　{SERGE%}.\n　　　좋아, 하자\n　　　싫어, 거절한다　{mend}\n',
    ('jp.csv', '94', '35'): r'{ZAPPA%}의 아내\n「“무지개” 소문은\n　정말이었구나……{bpage}\n　우리 양반도 지금은\n　무지개 두드리느라\n'
                            r'　밥 먹을 새도 없다니까.{bpage}\n　정말이지, 나이를 먹어도\n　애라니까!{mend}\n',
    ('jp.csv', '109', '26'): r'설마?\n그런 전설을\n믿는다는 거야……?{bpage}\n너희들,\n좀 이상한 거\n아니니?{mend}\n',
    ('jp.csv', '152', '51'): r'다음엔 {key(left)}{key(right)} 버튼으로 이동,\n먹이를 원하는 용 앞에서\n{key(0)} 버튼으로 먹이를 준다.{mend}\n',
    ('jp.csv', '161', '25'): r'예언자\n「참고로\n　두 세계 중 어느 쪽에\n　있는지는{bpage}\n　월드맵 위에서\n　{key(8)} 버튼으로\n'
                             r'　메뉴를 열고,{bpage}\n　월드 이름 표시를 ＯＮ으로\n　하면 표시된다네.{bpage}\n　확인해 보게.{mend}\n',
    ('jp.csv', '193', '76'): r'차림새에 좀 더 신경 쓰렴.\n멋진 여자애가 될 거야, 너는.\n틀림없어, 이 내가 보증하니까!{mend}\n',
    ('jp.csv', '214', '66'): r'{KORCHA%}\n「좋아, 그럼 나도\n　같이 가 주지.{mend}\n',
    ('jp.csv', '218', '19'): r'{DOC%}\n「{speed(72)}……또다시 내 손에서\n　둘도 없는 생명이 흘러\n　떨어지려 하고 있다……{bpage}\n'
                             r'　옛날과 똑같아.{wait(15)}\n　나는 그때와 하나도\n　변한 게 없어, 이토록\n　무력하다니……젠장!{mend}\n',
    ('jp.csv', '229', '1'): r'{speed(80)}어,{wait(5)} 어,{wait(5)} 들은 대로다.{wait(15)}\n므,{wait(5)} 무의미한 저항은,{wait(5)} 하,'
                            r'{wait(5)} 하지 마라.{wait(20)}\n오,{wait(5)} 얌전히 하……{mend}\n',
    ('jp.csv', '255', '0'): r'{speed(255)}-현재-{wend(255)}\n', ('jp.csv', '259', '0'): r'{speed(255)}-현재-{wend(255)}\n',
    ('jp.csv', '255', '1'): r'{speed(255)}-미래-{wend(255)}\n', ('jp.csv', '259', '1'): r'{speed(255)}-미래-{wend(255)}\n',
    ('jp.csv', '255', '2'): r'{speed(255)}-과거-{wend(255)}\n', ('jp.csv', '259', '2'): r'{speed(255)}-과거-{wend(255)}\n',
    ('jp.csv', '259', '3'): r'{speed(255)}-미래 유적-{wend(255)}\n',
    ('jp.csv', '379', '25'): r'쳇,\n너나없이\n{NIKKI%}, {NIKKI%} 하고\n시끄럽군.{bpage}\n저런 게 뭐가 좋다는 거야?\n'
                             r'악취미 옷차림을 하고\n헤실헤실\n노래나 부르고…….{bpage}\n중요한 건 완력이지!\n막상 때가 되면\n'
                             r'한 방 먹일 줄 알아야 하는 법!{mend}\n',
    ('jp.csv', '385', '9'): r'{FARGO%}\n「네놈 따위와 한패로\n　취급받고 싶지 않군……!{bpage}\n　그릇이 작군, {FARGO%}.{wait(15)}\n'
                            r'　나 자신이지만 한심해진다!{bpage}\n　{一人称}도 네놈 같은\n　겁쟁이가 되어 있을 가능성이\n　있었으니까!{mend}\n',
    ('jp.csv', '403', '4'): r'주의\n「그나저나 정말 불길하구먼.\n　인간 따위가……{bpage}\n　그때도 그랬지.\n　14년 전, 내게\n'
                            r'　인간이 찾아온다는 소식이\n　있던 날이었네.{bpage}\n　본 적도 없는 큰 폭풍이\n　불어닥쳤지.\n　온다던 인간은\n'
                            r'　오지 않았지만.{bpage}\n　필시 그 폭풍에\n　당했겠지.{bpage}\n　…………\n　그러고 보니 그 무렵이군.{bpage}\n'
                            r'　조난당한 뱃사람이\n　신의 문에 들어갔다는\n　소문이 난 게.\n　설마, 그 인간인가?{bpage}\n'
                            r'　흥, 뭐, 상관없는 일이지\n　그 얘기를 알던 영감은\n　이미 죽어 버렸으니.{mend}\n',
    ('jp.csv', '492', '13'): r'야마네코\n「루카 아슈티아\n　박사……{bpage}\n　정말이지 터무니없는\n　재능과 열정이야.\n'
                             r'　미쳤다고 해도 좋지.{bpage}\n　물론 그녀의 이론을\n　그녀 자신이\n　꾸민 것은 아니다.{bpage}\n'
                             r'　아마도 초대 책임자인\n　가슈의 소행이겠지.{mend}\n',
    ('jp.csv', '1462', '22'): r'아키야마　야스히로\n「쿵후 영화……{wait(30)}\n　최고라구요.{mend}\n\n',
    ('jp.csv', '1467', '3'): r'오시타 도오루\n「아빠, 엄마, 할머니,\n　형, 누나, 오카짱\n　케이지손, 신짱, 고로타,{bpage}\n'
                             r'　노리짱, 몬짱, 시마모짱,\n　……음, 그 밖에 많은 사람들\n　그리고 이 크로노 크로스를 플레이해\n'
                             r'　준 사람들{bpage}\n　해냈어, 나, 해냈어{mend}\n',
    ('jp.csv', '1504', '28'): r'{HARLEY%}\n「아, 좋은 아침,\n　현자 영감님!{mend}\n',
    ('btel_jp.csv', '396', '4'): r'{wmode 32 128}슈가르\n「응！？？？\n　아무 일도 안 생긴다.{mend}\n　어떻게 된 거다?',
    # Lines whose tags the PS1 -> PC conversion left in the wrong place (a name or a speech-style slot after the text
    # it belongs in front of, text after {mend}, the third party member's choice line) and a few lines hospi0 had
    # worded from the PS1 text the PC line no longer has. Written out by hand in the Japanese line's tag order
    # (release 0.1.4).
    ('jp.csv', '65', '1'): r'{speed(96)}네가 그……{wait(20)}\n１０년 전에 죽었다는\n꼬마 {SERGE%}의\n망령이라는 거냐?{mend}\n',
    ('jp.csv', '74', '38'): r'몽타주 그릴까?\n{speed(255)}　　　{PARTY0%}\n　　　{PARTY1%}\n　　　{PARTY2%}\n　　　사양한다{mend}\n',
    ('jp.csv', '74', '112'): r'누구를 점쳐 주랴?\n{speed(255)}　　　{PARTY0%}\n　　　{PARTY1%}\n　　　{PARTY2%}\n　　　그만둔다{mend}\n',
    ('jp.csv', '74', '127'): r'{GUILE%}는\n{color(2)}{itemwork(0)}{color(0)} 획득!{mend}\n',
    ('jp.csv', '74', '154'): r'{POSHUL%}\n「{怒り}!!{mend}\n',
    ('jp.csv', '76', '0'): r'{POSHUL%}\n「{怒り}!!{mend}\n',
    ('jp.csv', '80', '149'): r'?{mend}\n',
    ('jp.csv', '92', '17'): r'{SKELLY%}!!{mend}\n',
    ('jp.csv', '92', '24'): r'{SKELLY%}……{mend}\n',
    ('jp.csv', '99', '4'): r'{GRECO%}……{mend}\n',
    ('jp.csv', '112', '74'): r'누구를 점쳐 주랴?\n{speed(255)}　　　{PARTY0%}\n　　　{PARTY1%}\n　　　{PARTY2%}\n　　　그만둔다{mend}\n',
    ('jp.csv', '112', '89'): r'{GUILE%}는\n{color(2)}{itemwork(0)}{color(0)} 획득!{mend}\n',
    ('jp.csv', '112', '116'): r'{POSHUL%}\n「{怒り}!!{mend}\n',
    ('jp.csv', '114', '100'): r'?{mend}\n',
    ('jp.csv', '116', '5'): r'{NIKKI%}\n「{MARCY%}…….{mend}\n',
    ('jp.csv', '142', '47'): r'{playwork(0)}\n「{呼び名}, 가 볼까{促意語尾1}.{mend}\n',
    ('jp.csv', '144', '6'): r'{playwork(0)}\n「{呼び名}, 가 볼까{促意語尾1}.{mend}\n',
    ('jp.csv', '149', '18'): r'다리오\n「{RIDDEL%}……{mend}\n',
    ('jp.csv', '161', '30'): r'{playwork(0)}\n「어째서 {呼び名} 본인이\n　죽게\n　된 {問いかけ}……?{mend}\n',
    ('jp.csv', '161', '33'): r'{playwork(0)}\n「어째서 {呼び名} 본인이\n　죽게\n　된 {問いかけ}……?{mend}\n',
    ('jp.csv', '165', '53'): r'{KID%}\n「{SERGE%}!!{mend}\n',
    ('jp.csv', '196', '13'): r'{playwork(0)}\n「어쩌지{促意語尾1}?{wend(40)}\n',
    ('jp.csv', '210', '7'): r'{speed(32)}…………。{speed(64)}{wait(15)}\n돈이,{wait(5)} 모자라요.{mend}\n',
    ('jp.csv', '211', '39'): r'{ORLHA%}는\n{color(2)}{itemwork(3)}{color(0)} 획득{mend}\n',
    ('jp.csv', '213', '17'): r'{speed(255)}……{ORLHA%} 언니.{mend}\n',
    ('jp.csv', '218', '21'): r'{speed(64)}…{wait(1)}…{wait(1)}…{wait(1)}…{wait(1)}.{mend}\n',
    ('jp.csv', '226', '1'): r'{speed(64)}…{wait(0)}…{wait(0)}…{wait(0)}…{wait(0)}.{mend}\n',
    ('jp.csv', '226', '50'): r'{SERGE%},\n{color(4)}{itemwork(3)}{color(0)} 받음.{mend}\n',
    ('jp.csv', '228', '5'): r'에헤헤, 매번 감사합니다.{wait(15)}\n필요 없는 엘리먼트가 있으면\n또 이용해 주세요~.{mend}\n',
    ('jp.csv', '230', '13'): r'{POSHUL%}\n「…………{怒り}{mend}\n',
    ('jp.csv', '240', '34'): r'{speed(32)}………….{mend}\n',
    ('jp.csv', '248', '27'): r'{RAZZLY%}\n「{speed(96)}……슬프지만\n　나도 이해할 수 있어,\n　그 녀석이 한 말…….{bpage}\n'
                             r'　우리 요정도 숲의 일원이니까.{wait(20)}\n　하지만 말이야, 모두가 다\n　나쁜 사람만은 아니라고 생각해.{bpage}\n'
                             r'　초록을 사랑하고 작은 생명에게도\n　상냥하게 대해 주는\n　그런 인간도 분명\n　많이 있을 거야.{mend}\n',
    ('jp.csv', '250', '25'): r'{speed(255)}{color(3)}세계의 배꼽{color(0)}{wend(255)}\n',
    ('jp.csv', '251', '19'): r'{speed(255)}{color(3)}별의 탑{color(0)}{wend(255)}\n',
    ('jp.csv', '251', '28'): r'{speed(255)}{color(3)}세계의 배꼽{color(0)}{wend(255)}\n',
    ('jp.csv', '262', '60'): r'{PARTY1%}\n「{呼び名}!!{mend}\n',
    ('jp.csv', '262', '61'): r'{PARTY0%}\n「{呼び名}!!{mend}\n',
    ('jp.csv', '267', '21'): r'{GRECO%}\n「그런가…….\n　그것보다 조심해,\n　왠지 상황이 이상해.{mend}\n',
    ('jp.csv', '269', '0'): r'{PARTY1%}\n「이것이…….{mend}\n',
    ('jp.csv', '269', '1'): r'{PARTY0%}\n「이것이…….{mend}\n',
    ('jp.csv', '271', '12'): r'{HARLEY%}\n「{SERGE%}…….{mend}\n',
    ('jp.csv', '272', '46'): r'{PARTY1%}\n「{呼び名}!!{mend}\n',
    ('jp.csv', '272', '48'): r'{PARTY0%}\n「{呼び名}!!{mend}\n',
    ('jp.csv', '280', '34'): r'「{怒り}{mend}\n',
    ('jp.csv', '283', '39'): r'{MARCY%}\n「{KID%}…….{mend}\n',
    ('jp.csv', '283', '40'): r'{HARLEY%}\n「{KID%}…….{mend}\n',
    ('jp.csv', '283', '47'): r'{HARLEY%}\n「{SERGE%}…….{mend}\n',
    ('jp.csv', '296', '11'): r'{RAZZLY%},\n{color(2)}{itemwork(3)}{color(0)} 받음.{mend}\n',
    ('jp.csv', '296', '23'): r'{RAZZLY%},\n{color(2)}{itemwork(3)}{color(0)} 받음.{mend}\n',
    ('jp.csv', '307', '63'): r'「{SERGE%}…….{mend}\n',
    ('jp.csv', '308', '49'): r'「{SERGE%}…….{mend}\n',
    ('jp.csv', '346', '5'): r'{KARSH%}\n「…….{wait(15)}{mend}\n',
    ('jp.csv', '365', '0'): r'{PARTY2%}\n「{呼び名}!!{fwait(1)}{wend(1)}\n',
    ('jp.csv', '365', '3'): r'{PARTY1%}\n「{呼び名}!!{bwait}{fset(1)}{wend(1)}\n',
    ('jp.csv', '368', '0'): r'{PARTY1%}\n「{KID%}……!!{mend}\n',
    ('jp.csv', '368', '19'): r'기다려!{mend}\n',
    ('jp.csv', '368', '42'): r'{KID%}\n「…………{mend}\n',
    ('jp.csv', '389', '4'): r'{NIKKI%}\n「{MARCY%}…….{mend}\n',
    ('jp.csv', '390', '33'): r'{NIKKI%}\n「{MARCY%}…….{mend}\n',
    ('jp.csv', '390', '51'): r'{IRENES%}\n「{MARCY%}…….{mend}\n',
    ('jp.csv', '396', '0'): r'{PARTY1%}\n「{呼びかけ}{wait(30)}……{bpage}\n',
    ('jp.csv', '396', '2'): r'{PARTY0%}\n「{呼びかけ}{wait(30)}……{bpage}\n',
    ('jp.csv', '397', '25'): r'「…………{mend}\n',
    ('jp.csv', '397', '28'): r'「…………{mend}\n',
    ('jp.csv', '400', '3'): r'{IRENES%}는\n{color(2)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '400', '4'): r'{IRENES%}는\n{color(3)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '400', '5'): r'{IRENES%}는\n{color(4)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '402', '3'): r'{IRENES%}는\n{color(2)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '402', '4'): r'{IRENES%}는\n{color(3)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '402', '5'): r'{IRENES%}는\n{color(4)}{itemwork(3)}{color(0)}, 잔뜩 갖고 있어서\n포기했다.{mend}\n',
    ('jp.csv', '426', '3'): r'{STEENA%}는\n{color(3)}{itemwork(3)}{color(0)} 받음!{mend}\n',
    ('jp.csv', '427', '23'): r'{KARSH%}는\n{color(4)}{itemwork(0)}{color(0)} 획득!{mend}\n',
    ('jp.csv', '456', '4'): r'{PARTY0%}\n「{LEEA%}……?{mend}\n',
    ('jp.csv', '456', '5'): r'{PARTY1%}\n「{LEEA%}……?{mend}\n',
    ('jp.csv', '456', '6'): r'{PARTY2%}\n「{LEEA%}……?{mend}\n',
    ('jp.csv', '472', '11'): r'{speed(255)}　　　　그래도……{bwait}{fset(3)}{wend(1)}\n',
    ('jp.csv', '496', '43'): r'{PARTY0%},\n{color(2)}{itemwork(3)}{color(0)} 획득.{mend}\n',
    ('jp.csv', '496', '44'): r'{PARTY0%},\n{color(3)}{itemwork(3)}{color(0)} 획득.{mend}\n',
    ('jp.csv', '496', '45'): r'{PARTY0%},\n{color(4)}{itemwork(3)}{color(0)} 획득.{mend}\n',
    ('jp.csv', '1462', '18'): r'솔튼\n「푹 쉬십시오\n　임다!{mend}\n',
    ('jp.csv', '1504', '44'): r'　{SERGE%}……{mend}\n',
    ('btel_jp.csv', '462', '2'): r'{wmode 32 128}                                ４                {wend(60)}',
    ('btel_jp.csv', '462', '3'): r'{wmode 32 128}                                ３                {wend(60)}',
    ('btel_jp.csv', '462', '4'): r'{wmode 32 128}                                ２                {wend(60)}',
    ('btel_jp.csv', '462', '5'): r'{wmode 32 128}                                １                {wend(60)}',
    ('btel_jp.csv', '462', '6'): r'{wmode 32 128}                                ０                {wend(60)}',
    # Found by tools/text_check.py (0.1.5): colour tags behind the item name, a line break in front of {mend}, a word
    # space the layout does not narrow in a line without Hangul (written ']' here, see cc_text.narrow_spaces), the
    # indent of a question above its choices, a kana left in a battle line.
    ('jp.csv', '213', '2'): r'{speed(48)}{ORLHA%}……{wait(15)}\n언니.{mend}\n',
    ('jp.csv', '244', '40'): r'{PARTY1%}\n「{呼びかけ},]{呼び名}.{mend}\n',
    ('jp.csv', '244', '41'): r'{PARTY2%}\n「{呼びかけ},]{呼び名}.{mend}\n',
    ('jp.csv', '244', '42'): r'{PARTY0%}\n「{呼びかけ},]{呼び名}.{mend}\n',
    ('jp.csv', '479', '3'): r'　아래로 내려갈까?\n　　　내려간다\n　　　내려가지 않는다{mend}\n',
    ('jp.csv', '479', '4'): r'　아래로 내려갈까?\n　　　내려간다\n　　　내려가지 않는다{mend}\n',
    ('jp.csv', '503', '2'): r'{SERGE%},\n{color(4)}아이스건{color(0)}을 손에 넣었다.{mend}\n',
    ('jp.csv', '1462', '11'): r'슈가르\n「정말 괜찮은 거야?{bpage}\n　여기서 나가면 게임 종료인 거야.\n　　　괜찮은 거야\n　　　역시 그만두는 거야{mend}\n',
    ('jp.csv', '1462', '16'): r'솔튼\n「괜찮으십니까!?{bpage}\n　여기서 나가면 게임 종료입니다, 임다!\n　　　괜찮습니다, 임다!\n　　　잠깐 기다려 주십시오, 임다!{mend}\n',
    ('jp.csv', '1466', '3'): r'키고시 유스케\n「후~, 어떻게든\n　완성된 모양이야.{bpage}\n　힘들 때는\n　{SERGE%}님이\n　즐기고 있는 얼굴을\n'
                             r'　떠올리며 힘냈어요.{bpage}\n　즐거우셨나요?\n　　　　물론이지!\n　　　　최고였어!{mend}\n',
    ('jp.csv', '1493', '48'): r'리사\n「그런 것보다 역시\n　안 보여.{bpage}\n　……아, 있다 있다!{wait(30)}\n(그래, 비상금이랑 같이\n　넣어 뒀었지!{bpage}\n'
                              r'　{fset(1)}자, {LEENA%},\n　가자!!{mend}\n',
    ('btel_jp.csv', '414', '0'): r'{wmode 32 128}와호이 대장\n「어ーー이. 누구 없나ーー.{wend(60)}',
}


def main():
    p = os.path.join(ROOT, 'text', 'override.tsv')
    rows = ['file\tid\tmsg\tKO']
    for name, cells in T.items():
        for key, ko in cells.items():
            rows.append('\t'.join((name, key, '', ko)))
    for (name, f, m), ko in M.items():
        rows.append('\t'.join((name, f, m, ko)))
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(rows) + '\n')
    print('wrote', p, len(rows) - 1, 'overrides')


if __name__ == '__main__':
    main()
