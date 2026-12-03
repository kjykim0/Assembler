## 어셈블러 동작 디테일

* line2~7: 사용할 python라이브러리 import

* line9~33: 어셈블러에 사용할 변수, 상수 데이터 선언부, 명령어 선언
  - 프로그램 시작 주소(BASE), STACK시작부(STACK) 정의
  - 지시어 리스트 선언, 32비트 레지스터 선언 및 네이밍
  - R fotmat, I format명령어 func값 연결, SHIFT, LOAD, STORE, BRANCH...등 명령어 별 func값 정의
  - 연산자 없는 명령어 정의
  - 가상 명령어 목록(PSEUDO) 정의

* line 36~37: 에러 처리

* line 40~473 Line 클래스
* line40~48: Line클래스에서 이용할 데이터 필드
* line 51~53:
* line 56~75:
* line 78~96:
* line 99~118:
* line 121~133:
* line 136~155:
* line 157~206:
* line 210~213:
* line 216~220:
* line 222~224:
* line 227~228:
* line 231~235:
* line 238~289:
* line 292~323:
* line 326~328:
* line 331~332:
* line 335~473:
* line 476~501:
* line 504~505: 프로그램 시작 -> main함수 실행
