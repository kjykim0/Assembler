## 어셈블러 제작 과정 문서

# 1. 초기 코드 생성 프롬프트

프롬프트: 이 과제를 해야 하는데 어떻게 하는것이 좋을까? 사용해야 하는 언어부터 쭉 가이드라인을 만들어줘(RV32IM_어셈블러_과제.pdf첨부)

답변: C++에 익숙하더라도, 이번 과제는 성능이나 메모리 관리보다 문자열 파싱, 심볼 관리, 비트 인코딩, 바이너리 검증에 시간이 더 많이 듭니다. Python은 dict로 명령·레지스터·심볼 테이블을 만들고, bytearray와 int.to_bytes()로 출력하며, unittest로 테스트할 수 있어 외부 라이브러리 없이도 충분합니다....


프롬프트: 그러면 python을 이용하여 pdf파일의 내용을 구현하는 코드를 만들어줘
<br><br>

# 2. 검증 과정

### 2-1. 초기 코드 생성 시 AI가 같이 만들어준 pdf의 예제(스위치-LED, 카운터 증가) 표시 동작 확인

bin파일 생성 완료 후, CPUlator를 이용하여 정상 동작 확인
<br><br>
   
### 2-2. 어셈블러 동작 확인 코드 1(스톱워치 코드) 실행

문제: 어셈블 과정에서 py -3 assembler.py examples/asm_example1.s examples\asm_example1.s:44: invalid number: (1 << IRQ_TIMER) | (1 << IRQ_KEY) 오류 메세지 출력

프롬프트: (1 << IRQ_TIMER) | (1 << IRQ_KEY) 라는 부분에서 오류가 발생해, 여기서 오류가 발생하는 이유와 이 부분을 정상적으로 실행시키기 위해 코드를 어떻게 수정해야 할 지 알려줘

답변: 수정할 곳은 asm_example1.s의 44행이 아니라, assembler.py에서 피연산자를 숫자로 바꾸는 value() 함수입니다. 기존 함수는 42, 0x20, IRQ_TIMER처럼 숫자나 심볼 하나는 읽지만, (1 << IRQ_TIMER) | (1 << IRQ_KEY) 전체를 숫자 하나로 읽으려다 invalid number를 냅니다.

...assembler.py 상단에 import ast를 추가하고, 기존 value()를 아래 코드로 교체하세요. 기존 NAME, number(), AssemblyError는 그대로 둡니다. 이 코드는 이번 오류에 필요한 <<와 |만 추가하는 최소 수정안입니다.

해결: value() 수정안 채택 후 실행, 오류 메세지 미발생 확인
<br><br>

문제: 45: unsupported instruction/directive: csrs 오류 메세지 출력

프롬프트: 원래 코드에 csrs명령어를 구현하려면 어떻게 해야 할까?

답변: 어셈블리 코드에 csrs명령어 미포함 확인, 가상 명령어로 추가 필요

해결: AI코드 채택 후, PSEUDO목록에 csrs추가, extend에 csrs 케이스 추가 후 작동 코드 삽입
<br><br>

성공적으로 assemble후, CPUlator에서 example2 기능 정상 동작 확인

### 2-3 example2 정상 동작 확인

문제: At pc=fffffffc: Function clobbered register(s): sp 어셈블은 됐고 cpulator에서 실행시키니까 At pc=fffffffc: Function clobbered register(s): sp 이런 오류가 떠

답변: 가장 먼저 확인할 것은 sp 자체보다 jal이 복귀 주소를 ra에 저장했는지입니다. 지금까지 사용한 assembler_v2.py가 여전히 jal UPDATE_DISPLAY를 jal a0, UPDATE_DISPLAY로 변환한다면, 스톱워치가 첫 서브루틴에서 잘못된 주소로 복귀할 수 있습니다.

Function clobbered register(s): sp는 CPUlator가 함수 호출과 복귀 사이에 sp가 보존되지 않았다고 판단했다는 뜻입니다. 하지만 pc=fffffffc는 이 스톱워치의 정상 실행 주소가 아닙니다. 이 로그만으로 스택 코드가 잘못됐다고 단정하기보다, 먼저 호출과 복귀가 올바른 주소로 이어지는지 확인하세요.

해결: jal명령의 복귀 주소가 a0레지스터로 되어있던 것을 발견하고 ra레지스터로 수정
<br><br>

성공적으로 assemble후, CPUlator에서 example2 기능 정상 동작 확인

### 2-4. example3 정상 동작 확인

문제: 102: unsupported instruction/directive: bgtz 오류 메세지 출력

해결: 2-2의 csrs명령어 구현 방식을 참고하여 bgtz가상 명령어 추가
<br><br>

문제: 194: unsupported expression: SCREEN_H * 512 / 4 오류 메세지 출력

프롬프트: assembler.py의 value() 안에 있는 calculate()에 곱셈(*)과 정수 나눗셈(/)을 추가하면 됩니다. ast.parse()는 SCREEN_H * 512 / 4를 이미 정상적으로 분석합니다. 하지만 calculate()는 <<와 |만 처리하므로, 곱셈과 나눗셈이 들어간 식에서 unsupported expression을 냅니다.

해결: AI코드채용, calculate() 일부 수정 후 오류 메세지 미출력 확인
<br><br>

성공적으로 assemble후, CPUlator에서 example3 기능 정상 동작 확인

### 2-5. example4 동작 테스트

문제: 226: unsupported instruction/directive: bltz 오류 메세지 출력

해결: 2-2의 csrs명령어 구현 방식을 참고하여 bltz가상 명령어 추가
<br><br>

문제: 333: unsupported expression: '\r' 오류 메세지 출력

프롬프트: 333: unsupported expression: '\r' 이 오류는 어떻게 해결할까?

답변: quoted() 함수의 escapes 딕셔너리에 'r': '\r'을 추가하세요. '\r'은 캐리지 리턴(carriage return) 문자이며, 즉시값으로 쓰일 때는 ASCII 코드 13(0x0D) 으로 변환되어야 합니다.

해결: 답변 채택 후 캐리지리턴 문자가 escapes에 없는 것을 확인, escapes에 '\r' 추가
<br><br>

문제: 587: unsupported escape: \b

해결: '\b'도 escapes에 추가
<br><br>

문제: 407: unsupported expression: -'0' 에러 메시지

프롬프트: 407: unsupported expression: -'0' 이 오류는 뭐야?

답변: -'0'은 숫자 0이 아니라, 문자 '0'의 ASCII 값인 48에 마이너스를 붙인 -48입니다. ...현재 number()는 '0' 단독으로는 처리하지만, 앞에 -가 붙으면 문자 리터럴로 인식하지 못합니다. 
이후 ast.parse()는 이 식을 문자 리터럴에 적용된 단항 마이너스로 분석하지만, calculate()가 단항 연산과 문자 리터럴을 처리하지 않아 unsupported expression이 발생합니다. 
최소 수정: number()에서 부호가 붙은 문자 처리 number()의 첫 if t.startswith("'"): 블록만 아래 코드로 교체하세요.

해결: AI코드 채택 후, 에러 메세지 미출력 확인
<br><br>

문제: 414: unsupported expression: -'a' + 10 에러 메시지

프롬프트: 414: unsupported expression: -'a' + 10 이건 뭐야?

답변: 앞서 number()에 추가한 수정은 -'0'처럼 부호가 붙은 문자 하나만 처리합니다. 이번에는 + 10까지 붙은 복합식이므로, value() 안의 calculate()가 문자 상수, 단항 마이너스(-), 덧셈(+)을 모두 처리해야 합니다.

해결: AI수정 코드 채택 후 정상적으로 어셈블 확인
<br><br>

성공적으로 assemble후, CPUlator에서 example4 기능 정상 동작 확인

### 2.6 전체 코드 재검증

프롬프트: 수정한 전체 코드에 문제점 있을까?

답변: 1. 우선 수정: 분기·jal 대상의 4바이트 정렬 검사

현재 encode() 안의 offset()은 오프셋이 홀수인지만 검사합니다. 그래서 jal x0, 2처럼 2바이트 단위로는 인코딩할 수 있지만, 이 과제의 압축 명령 없는 RV32IM에서는 실행할 수 없는 주소도 허용합니다. 어셈블은 성공하지만 실제로 그 주소로 점프하면 명령어 주소 정렬 예외가 날 수 있습니다.

해결: 미채택, 4바이트 정렬은 메뉴얼에 명시되어있지 않으므로 예외처리는 하지 않았다.
<br><br>

과제 범위에서 그런 대상을 어셈블 단계에서 막으려면, offset()의 기존 if v & 1: 검사를 다음으로 바꾸세요.

답변: 2. li는 상수 수식은 되지만, 라벨이 섞인 수식은 안 됩니다. ...배포 예제가 라벨 주소를 la로만 가져온다면, 제출 직전에 이 부분을 바꿀 필요는 없습니다.

해결: 미채택, 메뉴얼에 li의 라벨 지원은 명시되어있지 않고 배포 예제에서도 문제 없기 때문에 li는 수정하지 않았다.
<br><br>

프롬프트: example1~4파일을 입력해줄 텐데 이 파일들이 assemble.py코드로 어셈블 과정에서 문제가 생길 여지가 있는지 분석해줘
답변: 정상적으로 어셈블되었다.

예제 1~4, 전체 코드 검증 완료, 정상 작동 확인
<br><br>

프롬프트: 코드 전체 한줄씩 분석해줘
해결: 코드의 전체적인 구조에 대해 이해하고 주요 기능이 올바른 로직으로 작성되있음을 확인하였다.

