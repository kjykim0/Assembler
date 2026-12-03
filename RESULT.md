# 어셈블러 프로그램 검증 결과 문서 (assembler.py)

## 1. 검증 요약
총 4개의 어셈블리 예제를 통해 기본 명령어 처리, 심볼 테이블 생성, 주소 계산, 실제 시뮬레이터 실행 여부를 검증했습니다.

| 예제 번호 | 파일명 | 어셈블 성공 | 시뮬레이터 실행 |
| :--- | :--- | :---: | :---: |
| 예제 1 | `test1.asm` | O | O |
| 예제 2 | `test2.asm` | O | O |
| 예제 3 | `test3.asm` | O | O |
| 예제 4 | `test4.asm` | O | O |

---
<br><br>
## 2. 예제별 검증 결과

### 예제 1: `test1.asm`
* **검증 및 실행 확인**:
  * asm_example1.bin과 asm_example2.lst파일이 정상적으로 생성됨을 확인하였습니다.
  * CPUlator에서 인터럽트에 의해 KEY0을 눌렀다가 뗄 때 HEX5_0값이 증가/정지하고 LED0가 점등함을 확인하였습니다.
  * KEY1을 뗄 때 HEX5_0값이 0으로 초기화되고 스톱워치가 정지하는 것을 확인하였습니다.
    <br>
  
  ![example1](./asm_example_img/example1_img.png)

<br><br>
### 예제 2: `test2.asm`
* **검증 및 실행 확인**:
  * 프로그램 시작 시 JTAG UART에 시작 안내 메세지가 출력되는 것을 확인했습니다.
  * KEY0를 뗐을 때 랜덤 타이밍에 LED9이 점등됨을 확인했습니다.
  * LED가 점등되고 KEY0를 떼면 LED가 점등되고 반응할 때까지의 시간이 출력됨을 확인했습니다.
  * LED가 점등되기 전에 KEY0를 떼면 FAIL이 뜨는 것을 확인했습니다.
    <br>
    
  ![example2](./asm_example_img/example2_img.png)
<br><br>
### 예제 3: `test3.asm`
* **검증 및 실행 확인**:
  * asm_example3.bin과 asm_example3.lst파일이 정상적으로 생성됨을 확인하였습니다.
  * CPUlator에서 SW2_0이 눌려있는 동안 SPEED가 각각 4, 2, 1증가함을 확인하였습니다.
  * 공이 벽에 부딪힐 때 BOUNCE값이 증가함을 확인하였습니다.
  * KEY1을 뗄 때 BOUNCE값이 0으로 초기화되는 것을 확인하였습니다.
  * KEY0을 뗄 때 공의 색이 바뀌는 것을 확인하였습니다.
    <br>
    
  ![example3](./asm_example_img/example3_img.png)
<br><br>
### 예제 4: `test4.asm`
* **검증 및 실행 확인**:
  * 프로그램 실행 후, JTAG UART에 안내 메세지가 출력되는 것을 확인했습니다.
  * HELP를 입력하니 사용 가능 명령어들이 출력됨을 확인했습니다.
  * LED 0x155를 입력하니 0, 2, 4, 6, 8번 LED가 점등됨을 확인했습니다.
  * HEX 123을 입력하니 HEX3_0에 123이 출력됨을 확인했습니다.
  * HEX 1234567을 입력하니 오류 가이드가 출력됨을 확인했습니다.
  * SW2_1 누른 후, SW를 입력하니 현재 SW상태(0x6)가 출력됨을 확인했습니다.
  * TIMER 50을 입력하니 LED9가 빠른 속도로 점등함을 확인했습니다.
  * TIMER 0을 입력하니 LED9의 상태가 고정되는 것을 확인했습니다.
    <br>
    
  ![example4](./asm_example_img/example4_img.png)
<br><br>
 ## 실행 결과 동영상
 예제 2, 4번 실행 영상 링크: https://youtu.be/itr412kVdeo?si=Vzq5QKc_xsS0uUNY
