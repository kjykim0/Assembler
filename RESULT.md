# 어셈블러 검증 결과 보고서 (RESULT)

## 1. 검증 요약
총 4개의 어셈블리 예제를 통해 기본 명령어 처리, 심볼 테이블 생성, 주소 계산, 실제 시뮬레이터 실행 여부를 검증했습니다.

| 예제 번호 | 파일명 | 어셈블 성공 | 시뮬레이터 실행 |
| :--- | :--- | :--- | :---: | :---: |
| 예제 1 | `test1.asm` | O | O |
| 예제 2 | `test2.asm` | O | O |
| 예제 3 | `test3.asm` | O | O |
| 예제 4 | `test4.asm` | O | O |

---

## 2. 예제별 상세 검증 결과

### 예제 1: `test1.asm`
* **검증 목적**: 기본적인 Opcode 매핑과 16진수 주소 할당이 정확한지 확인합니다.
* **입력 코드 (`test1.asm`)**:
```assembly
COPY    START   1000
FIRST   LDA     ALPHA
        ADD     BETA
        STA     GAMMA
ALPHA   WORD    5
BETA    WORD    10
GAMMA   RESW    1
        END     FIRST
```
* **생성된 Symbol Table**:
  * `FIRST`: `1000`
  * `ALPHA`: `1009`
  * `BETA`: `100C`
  * `GAMMA`: `100F`
* **생성된 Object Code**:
```text
H^COPY  ^001000^000012
T^001000^0F^001009^18100C^0C100F^000005^00000A
E^001000
```
* **검증 및 실행 확인**:
  * `LDA ALPHA`의 경우 Opcode(`00`)와 `ALPHA`의 주소(`1009`)가 결합하여 `001009`로 정확히 번역됨을 확인했습니다.
  * 시뮬레이터 로드 후 실행 시 `GAMMA` 위치(`100F`)에 `5 + 10 = 15(0x0F)`가 정상 저장됨을 확인했습니다.
