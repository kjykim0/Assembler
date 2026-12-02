## 어셈블러 제작 과정 문서

1. 초기 코드 생성 프롬프트
프롬프트: 이 과제를 해야 하는데 어떻게 하는것이 좋을까? 사용해야 하는 언어부터 쭉 가이드라인을 만들어줘(RV32IM_어셈블러_과제.pdf첨부)

답변: C++에 익숙하더라도, 이번 과제는 성능이나 메모리 관리보다 문자열 파싱, 심볼 관리, 비트 인코딩, 바이너리 검증에 시간이 더 많이 듭니다. Python은 dict로 명령·레지스터·심볼 테이블을 만들고, bytearray와 int.to_bytes()로 출력하며, unittest로 테스트할 수 있어 외부 라이브러리 없이도 충분합니다....

프롬프트: 그러면 python을 이용하여 pdf파일의 내용을 구현하는 코드를 만들어줘

2. 검증 과정
2-1. 초기 코드 생성 시 AI가 같이 만들어준 pdf의 예제(스위치-LED, 카운터 증가) 표시 동작 CPUlator를 이용하여 검증 - bin파일 생성 완료 후, 정상 동작 확인
2-2. 어셈블러 동작 확인 코드 1(스톱워치 코드) 실행 - 어셈블 과정에서 py -3 assembler.py examples/asm_example1.s examples\asm_example1.s:44: invalid number: (1 << IRQ_TIMER) | (1 << IRQ_KEY) 오류 메세지 출력

프롬프트: (1 << IRQ_TIMER) | (1 << IRQ_KEY) 라는 부분에서 오류가 발생해, 여기서 오류가 발생하는 이유와 이 부분을 정상적으로 실행시키기 위해 코드를 어떻게 수정해야 할 지 알려줘
답변: 수정할 곳은 asm_example1.s의 44행이 아니라, assembler.py에서 피연산자를 숫자로 바꾸는 value() 함수입니다. 기존 함수는 42, 0x20, IRQ_TIMER처럼 숫자나 심볼 하나는 읽지만, (1 << IRQ_TIMER) | (1 << IRQ_KEY) 전체를 숫자 하나로 읽으려다 invalid number를 냅니다.
...assembler.py 상단에 import ast를 추가하고, 기존 value()를 아래 코드로 교체하세요. 기존 NAME, number(), AssemblyError는 그대로 둡니다. 이 코드는 이번 오류에 필요한 <<와 |만 추가하는 최소 수정안입니다.

결과: value() 수정안 채택 후 실행: 45: unsupported instruction/directive: csrs 오류 메세지 출력
csrs 가상 코드 추가

프롬프트: 원래 코드에 csrs명령어를 구현하려면 어떻게 해야 할까?


메뉴얼에 csrs명령어 미포함 확인, 
