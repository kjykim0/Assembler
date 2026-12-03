## 📁 저장소 구조 안내
* `/assembler.py` : 어셈블러 소스 코드
* `/examples` : 검증용 어셈블리 예제 파일 4종
* [WORK.md](./WORK.md) : 어셈블러 동작 디테일
* [PROCESS.md](./PROCESS.md) : 프로그램 제작 과정, AI 프롬프트, 에러 수정 및 검증 과정
* [RESULT.md](./RESULT.md) : 예제 4종에 대한 검증 결과 및 출력물
<br><br>

## 프로그램 설명
어셈블리 파일을 바이너리 파일로 변환하는 어셈블러 프로그램
<br><br>

## 실행 환경
Windows PowerShell, Python 3.10 이상
<br><br>

## 실행 방법
예시) py -3 assembler.py examples/asm_example1.s

1. 해당 명령을 입력하여 asm_example1.lst와 asm_example1.bin파일 생성

2. CPUlator의 File -> Load / Save Memory에서 Format을 Raw, Start adress를 00010000, Load from file에서 asm_example1.bin파일 선택

3. pc값을 00010000으로 설정 후 continue누르기
