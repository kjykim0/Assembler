"""Two-pass assembler for the assignment's RV32IM + Zicsr subset."""
import argparse
import re
import sys
import ast;
from dataclasses import dataclass
from pathlib import Path

BASE, STACK = 0x10000, 0x40000
SECTIONS = ('.text', '.data', '.bss')
FIXED = {'TEXT_START': BASE, '_stack_top': STACK}
DERIVED = {'_data_start', '_bss_start', '_bss_end'}
NAME = re.compile(r'[A-Za-z_.][A-Za-z0-9_.]*\Z')
REG = {f'x{i}': i for i in range(32)}
REG.update(zip('zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split(), range(32)))
REG['fp'] = 8
CSR = dict(zip('mstatus mie mtvec mscratch mepc mcause mtval mip mhartid'.split(),
               (0x300, 0x304, 0x305, 0x340, 0x341, 0x342, 0x343, 0x344, 0xf14)))
R = {n: (f, 0) for f, n in enumerate('add sll slt sltu xor srl or and'.split())}
R.update(sub=(0, 32), sra=(5, 32))
R.update({n: (f, 1) for f, n in enumerate('mul mulh mulhsu mulhu div divu rem remu'.split())})
I = dict(zip('addi slti sltiu xori ori andi'.split(), (0, 2, 3, 4, 6, 7)))
SHIFT = {'slli': (1, 0), 'srli': (5, 0), 'srai': (5, 32)}
LOAD = dict(zip('lb lh lw lbu lhu'.split(), (0, 1, 2, 4, 5)))
STORE = {'sb': 0, 'sh': 1, 'sw': 2}
BRANCH = dict(zip('beq bne blt bge bltu bgeu'.split(), (0, 1, 4, 5, 6, 7)))
CSROP = dict(zip('csrrw csrrs csrrc csrrwi csrrsi csrrci'.split(), (1, 2, 3, 5, 6, 7)))
CONST = {'ecall': 0x73, 'ebreak': 0x100073, 'fence': 0x0ff0000f,
         'mret': 0x30200073, 'wfi': 0x10500073}
SWAP = {'bgt': 'blt', 'ble': 'bge', 'bgtu': 'bltu', 'bleu': 'bgeu'}
PSEUDO = set('li la mv nop not neg j jr call ret beqz bnez bgtz bltz csrs csrr csrw csrsi csrci'.split()) | SWAP.keys()
REAL = set().union(R, I, SHIFT, LOAD, STORE, BRANCH, CSROP, CONST, {'lui', 'auipc', 'jal', 'jalr'})
WIDTH = {'.byte': 1, '.half': 2, '.word': 4}


class AssemblyError(ValueError):
    pass


@dataclass
class Line:
    no: int
    source: str
    label: str | None
    op: str
    args: list[str]
    address: int = 0
    size: int = 0


def count(args, n):
    if len(args) != n:
        raise AssemblyError(f'expected {n} operands, got {len(args)}')


def split_quoted(text, separator, once=False):
    parts, start, quote, escaped = [], 0, None, False
    for i, ch in enumerate(text):
        if quote:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == separator:
            if once:
                return [text[:i], text[i+1:]]
            parts.append(text[start:i])
            start = i + 1
    if quote:
        raise AssemblyError('unterminated quoted literal')
    return parts + [text[start:]]


def parse(source):
    for no, raw in enumerate(source.splitlines(), 1):
        try:
            text = split_quoted(raw, '#', True)[0].strip()
            if not text:
                continue
            label = None
            pieces = split_quoted(text, ':', True)
            if len(pieces) == 2:
                label, text = (p.strip() for p in pieces)
                if not NAME.fullmatch(label):
                    raise AssemblyError(f'invalid label: {label}')
            fields = text.split(None, 1)
            args = [p.strip() for p in split_quoted(fields[1], ',')] if len(fields) == 2 else []
            if any(not p for p in args):
                raise AssemblyError('empty operand')
            yield Line(no, raw, label, fields[0].lower() if fields else '', args)
        except AssemblyError as exc:
            raise AssemblyError(f'{no}: {exc}') from exc


def quoted(token, quote):
    if len(token) < 2 or token[0] != quote or token[-1] != quote:
        raise AssemblyError(f'invalid quoted literal: {token}')
    escapes = {'n': '\n', 'r': '\r', 'b': '\b', 't': '\t', '0': '\0', '\\': '\\', '"': '"', "'": "'"}
    result, escaped = [], False
    for ch in token[1:-1]:
        if escaped:
            if ch not in escapes:
                raise AssemblyError(f'unsupported escape: \\{ch}')
            result.append(escapes[ch])
            escaped = False
        elif ch == '\\':
            escaped = True
        elif ch == quote:
            raise AssemblyError(f'invalid quoted literal: {token}')
        else:
            result.append(ch)
    if escaped:
        raise AssemblyError('unfinished escape')
    return ''.join(result)


def number(t):
    if t.startswith(("'", "-'", "+'")):
        sign = -1 if t[0] == '-' else 1
        literal = t[1:] if t[0] in '+-' else t
        s = quoted(literal, "'")
        if len(s) == 1:
            return sign * ord(s)

    elif re.fullmatch(r'[+-]?(?:0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+)', t):
        body = t.lstrip('+-').lower()
        if len(body) <= 128:
            return int(t, 0 if body.startswith(('0x', '0b')) else 10)
    raise AssemblyError(f'invalid number: {t}')


def value(t, symbols):
    t = t.strip()

    # 기존 동작 유지: 심볼 하나는 심볼 테이블에서 바로 조회한다.
    if NAME.fullmatch(t):
        if t not in symbols:
            raise AssemblyError(f"undefined symbol: {t}")
        return symbols[t]

    # 기존 동작 유지: 숫자 하나는 기존 number()로 처리한다.
    try:
        return number(t)
    except AssemblyError:
        pass

    # 숫자 하나가 아니면 표현식으로 분석한다. 실행하는 것은 아니다.
    try:
        root = ast.parse(t, mode="eval").body
    except (SyntaxError, ValueError) as exc:
        raise AssemblyError(f"invalid expression: {t}") from exc

    def calculate(node):
        # 숫자 상수: 10, 0x20 등
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value

        # 문자 상수: 'a' → 97. 기존 quoted()로 이스케이프도 처리한다.
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            literal = ast.get_source_segment(t, node) or ""
            if literal.startswith("'"):
                char = quoted(literal, "'")
                if len(char) == 1:
                    return ord(char)

        # IRQ_TIMER, SCREEN_H 같은 심볼
        if isinstance(node, ast.Name):
            return value(node.id, symbols)

        # 값 앞에 붙은 부호: -'a', +(1 + 2) 등
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -calculate(node.operand)
            if isinstance(node.op, ast.UAdd):
                return calculate(node.operand)

        # 두 값 사이의 연산
        if isinstance(node, ast.BinOp):
            left = calculate(node.left)
            right = calculate(node.right)

            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise AssemblyError(f"division by zero: {t}")
                quotient = abs(left) // abs(right)
                return -quotient if (left < 0) != (right < 0) else quotient
            if isinstance(node.op, ast.LShift):
                if not 0 <= right <= 63:
                    raise AssemblyError(f"shift count out of range: {right}")
                return left << right
            if isinstance(node.op, ast.BitOr):
                return left | right

        raise AssemblyError(f"unsupported expression: {t}")

    return calculate(root)



def bounded(v, lo, hi, what):
    if not lo <= v <= hi:
        raise AssemblyError(f'{what} {v} outside [{lo}, {hi}]')
    return v


def reg(t):
    if t not in REG:
        raise AssemblyError(f'invalid register: {t}')
    return REG[t]


def signed32(v):
    bounded(v, -(1 << 31), (1 << 32)-1, '32-bit value')
    return v - (1 << 32) if v >= (1 << 31) else v


def iword(op, f, d, a, imm):
    return ((imm & 0xfff) << 20) | (a << 15) | (f << 12) | (d << 7) | op


def memory(t, syms):
    m = re.fullmatch(r'([^()]*)\(\s*([^()\s]+)\s*\)', t)
    if not m:
        raise AssemblyError(f'expected imm(register), got {t}')
    return reg(m[2]), bounded(value(m[1].strip() or '0', syms), -2048, 2047, 'offset')


def encode(op, args, pc, syms):
    def val(t):
        return value(t, syms)

    def offset(t, bits):
        v = val(t) - pc if NAME.fullmatch(t) else val(t)
        bounded(v, -(1 << (bits-1)), (1 << (bits-1))-2, 'PC-relative offset')
        if v & 1:
            raise AssemblyError(f'odd PC-relative offset: {v}')
        return v & ((1 << bits)-1)

    if op in CONST:
        count(args, 0)
        return CONST[op]
    if op in R:
        count(args, 3)
        d, a, b = map(reg, args)
        f, g = R[op]
        return (g << 25) | (b << 20) | (a << 15) | (f << 12) | (d << 7) | 0x33
    if op in I or op in SHIFT:
        count(args, 3)
        d, a, v = reg(args[0]), reg(args[1]), val(args[2])
        if op in SHIFT:
            f, g = SHIFT[op]
            return iword(0x13, f, d, a, (g << 5) | bounded(v, 0, 31, 'shamt'))
        return iword(0x13, I[op], d, a, bounded(v, -2048, 2047, 'immediate'))
    if op in LOAD or op == 'jalr' or op in STORE:
        count(args, 2)
        r = reg(args[0])
        a, v = memory(args[1], syms)
        if op in STORE:
            return ((v & 0xfe0) << 20) | (r << 20) | (a << 15) | (STORE[op] << 12) | ((v & 31) << 7) | 0x23
        return iword(0x67 if op == 'jalr' else 0x03, LOAD.get(op, 0), r, a, v)
    if op in BRANCH:
        count(args, 3)
        a, b, v = reg(args[0]), reg(args[1]), offset(args[2], 13)
        return ((v & 0x1000) << 19) | ((v & 0x7e0) << 20) | (b << 20) | (a << 15) | (BRANCH[op] << 12) | ((v & 0x1e) << 7) | ((v & 0x800) >> 4) | 0x63
    if op in ('lui', 'auipc'):
        count(args, 2)
        v = bounded(val(args[1]), -(1 << 19), (1 << 20)-1, 'U immediate')
        return ((v & 0xfffff) << 12) | (reg(args[0]) << 7) | (0x37 if op == 'lui' else 0x17)
    if op == 'jal':
        count(args, 2)
        v = offset(args[1], 21)
        return ((v & 0x100000) << 11) | ((v & 0x7fe) << 20) | ((v & 0x800) << 9) | (v & 0xff000) | (reg(args[0]) << 7) | 0x6f
    if op in CSROP:
        count(args, 3)
        d, c, a = args
        csr = CSR[c] if c in CSR else bounded(val(c), 0, 4095, 'CSR number')
        f = CSROP[op]
        return iword(0x73, f, reg(d), bounded(val(a), 0, 31, 'CSR uimm') if f >= 5 else reg(a), csr)
    raise AssemblyError(f'unsupported instruction: {op}')


def expand(op, a, pc, syms):
    if op in ('li', 'la'):
        count(a, 2)
        d, t = a
        v = value(t, syms)
        v = signed32(v if op == 'li' else v - pc)
        if op == 'li' and -2048 <= v <= 2047:
            return [('addi', [d, 'x0', str(v)])]
        hi = (v + 0x800) >> 12
        lo = v - (hi << 12)
        return [('lui' if op == 'li' else 'auipc', [d, str(hi & 0xfffff)]), ('addi', [d, d, str(lo)])]
    if op == 'jal' and len(a) == 1:
        return [('jal', ['ra', a[0]])]
    if op in ('nop', 'ret'):
        count(a, 0)
        return [('addi', ['x0', 'x0', '0'])] if op == 'nop' else [('jalr', ['x0', '0(ra)'])]
    if op in ('j', 'jr', 'call'):
        count(a, 1)
        return [('jalr', ['x0', f'0({a[0]})'])] if op == 'jr' else [('jal', ['ra' if op == 'call' else 'x0', a[0]])]
    if op in ('mv', 'not', 'neg', 'beqz', 'bnez', 'bgtz', 'bltz', 'csrs', 'csrr', 'csrw', 'csrsi', 'csrci'):
        count(a, 2)
        x, y = a
        return [{'mv': ('addi', [x, y, '0']), 'not': ('xori', [x, y, '-1']),
                 'neg': ('sub', [x, 'x0', y]), 'beqz': ('beq', [x, 'x0', y]),
                 'bgtz': ('blt', ['x0', x, y]), 'bltz': ('blt', [x, 'x0', y]),
                 'bnez': ('bne', [x, 'x0', y]), 'csrs': ('csrrs', ['x0', x, y]),
                 'csrr': ('csrrs', [x, y, 'x0']),'csrw': ('csrrw', ['x0', x, y]), 
                 'csrsi': ('csrrsi', ['x0', x, y]), 'csrci': ('csrrci', ['x0', x, y])}[op]]
    if op in SWAP:
        count(a, 3)
        return [(SWAP[op], [a[1], a[0], a[2]])]
    return [(op, a)]


def string_data(op, args):
    count(args, 1)
    return quoted(args[0], '"').encode('utf-8') + (b'\0' if op == '.asciz' else b'')


def up(v, n):
    return (v+n-1) & -n


def assemble(source):
    """Return (raw bytes, listing). Raise AssemblyError before writing files."""
    constants = dict(FIXED)
    kinds = {'TEXT_START': 'T', '_stack_top': '='}
    sections = {s: [] for s in SECTIONS}
    names = set(FIXED) | DERIVED
    globals_ = {}
    warnings = []
    section = '.text'
    for line in parse(source):
        op, a = line.op, line.args
        try:
            if line.label:
                if line.label in names:
                    raise AssemblyError(f'duplicate or reserved symbol: {line.label}')
                names.add(line.label)
            if op in SECTIONS or op in ('.equ', '.globl', '.global'):
                if line.label:
                    sections[section].append(Line(line.no, line.source, line.label, '', []))
                if op in SECTIONS:
                    count(a, 0)
                    section = op
                else:
                    count(a, 2 if op == '.equ' else 1)
                    if not NAME.fullmatch(a[0]):
                        raise AssemblyError(f'invalid symbol name: {a[0]}')
                    if op == '.equ':
                        if a[0] in names:
                            raise AssemblyError(f'duplicate or reserved symbol: {a[0]}')
                        constants[a[0]] = value(a[1], constants)
                        kinds[a[0]] = '='
                        names.add(a[0])
                    else:
                        globals_[a[0]] = line.no
            else:
                sections[section].append(line)
        except AssemblyError as exc:
            raise AssemblyError(f'{line.no}: {exc}') from exc

    syms = dict(constants)
    pc = BASE
    for section, lines in sections.items():
        if section != '.text':
            pc = up(pc, 16)
            key = '_data_start' if section == '.data' else '_bss_start'
            syms[key], kinds[key] = pc, section[1].upper()
        for line in lines:
            line.address = pc
            op, a = line.op, line.args
            try:
                if line.label:
                    syms[line.label], kinds[line.label] = pc, section[1].upper()
                if not op:
                    continue
                if section == '.bss' and op not in ('.align', '.space'):
                    raise AssemblyError(f'{op} cannot emit bytes in .bss')
                if op == '.align' or op == '.space':
                    count(a, 1)
                    n = value(a[0], constants)
                    line.size = up(pc, 1 << bounded(n, 0, 31, 'alignment exponent'))-pc if op == '.align' else bounded(n, 0, STACK-BASE, 'space')
                elif op in WIDTH:
                    if not a:
                        raise AssemblyError('expected at least one data operand')
                    line.size = WIDTH[op]*len(a)
                    if WIDTH[op] > 1 and pc % WIDTH[op]:
                        warnings.append(f'{line.no}: unaligned {op} at 0x{pc:08X}')
                elif op in ('.ascii', '.asciz'):
                    line.size = len(string_data(op, a))
                elif op in REAL or op in PSEUDO:
                    if section != '.text' or pc % 4:
                        raise AssemblyError('instruction must be 4-byte aligned in .text')
                    line.size = 8 if op in ('li', 'la') else 4
                    if op == 'li':
                        count(a, 2)
                        # All non-constant address symbols are >= BASE and < 2^31.
                        if a[1] in constants or not NAME.fullmatch(a[1]):
                            v = signed32(value(a[1], constants))
                            line.size = 4 if -2048 <= v <= 2047 else 8
                else:
                    raise AssemblyError(f'unsupported instruction/directive: {op}')
                pc += line.size
                if pc > STACK:
                    raise AssemblyError('image layout exceeds _stack_top')
            except AssemblyError as exc:
                raise AssemblyError(f'{line.no}: {exc}') from exc
        if section == '.text':
            text_end = pc
        elif section == '.data':
            data_end = pc
    syms['_bss_end'], kinds['_bss_end'] = pc, 'B'
    for symbol, no in globals_.items():
        if symbol not in syms:
            raise AssemblyError(f'{no}: undefined global symbol: {symbol}')
    if '_start' in syms and (kinds['_start'] != 'T' or syms['_start'] != BASE):
        raise AssemblyError('_start must be at 0x00010000 in .text')

    image = bytearray((data_end if data_end > syms['_data_start'] else text_end)-BASE)
    listing = ['ADDRESS  ENCODING  SOURCE']
    for section, lines in sections.items():
        if section == '.data' and len(image)+BASE > text_end and text_end < syms['_data_start']:
            listing.append(f'{text_end:08X}           <{syms["_data_start"]-text_end} bytes of section padding>')
        for line in lines:
            op, a, addr = line.op, line.args, line.address
            data = b''
            try:
                if section == '.bss':
                    listing.append(f'{addr:08X}           {line.source} [BSS: {line.size} bytes]')
                    continue
                if op in ('.space', '.align'):
                    data = bytes(line.size)
                elif op in WIDTH:
                    w = WIDTH[op]
                    lo, hi = -(1 << (8*w-1)), (1 << (8*w))-1
                    data = b''.join((bounded(value(t, syms), lo, hi, op) & hi).to_bytes(w, 'little') for t in a)
                elif op in ('.ascii', '.asciz'):
                    data = string_data(op, a)
                elif op:
                    for ix, (real, operands) in enumerate(expand(op, a, addr, syms)):
                        pc = addr+4*ix
                        word = encode(real, operands, pc, syms)
                        data += word.to_bytes(4, 'little')
                        detail = f'{real} {", ".join(operands)}'.rstrip()
                        listing.append(f'{pc:08X}  {word:08X}  {detail}' + (f'  | {line.source.strip()}' if ix == 0 else ''))
                if len(data) != line.size:
                    raise AssemblyError('internal error: pass sizes disagree')
                if data:
                    start = addr-BASE
                    image[start:start+len(data)] = data
                if not op or op.startswith('.'):
                    preview = data[:8].hex(' ').upper() + (' ...' if len(data)>8 else '')
                    listing.append(f'{addr:08X}  {preview:<23} {line.source.strip()}')
            except AssemblyError as exc:
                raise AssemblyError(f'{line.no}: {exc}') from exc
    listing += ['', 'SYMBOLS']
    for name, v in sorted(syms.items()):
        listing.append(f'{name:<20} {v & 0xffffffff:08X} {kinds[name]} {"G" if name in globals_ else ""}'.rstrip())
    if warnings:
        listing += ['', 'WARNINGS', *warnings]
    return bytes(image), '\n'.join(listing)+'\n'


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path)
    cli.add_argument('-o', '--output', type=Path)
    cli.add_argument('--no-listing', action='store_true')
    args = cli.parse_args()
    output = args.output or args.source.with_suffix('.bin')
    lst = output.with_suffix('.lst')
    try:
        paths = [args.source.resolve(), output.resolve()]
        if not args.no_listing:
            paths.append(lst.resolve())
        if len(set(paths)) != len(paths):
            raise AssemblyError('input, binary and listing paths must be different')
        data, listing = assemble(args.source.read_text(encoding='utf-8-sig'))
        output.write_bytes(data)
        if not args.no_listing:
            lst.write_text(listing, encoding='utf-8')
        if '\nWARNINGS\n' in listing:
            for warning in listing.split('\nWARNINGS\n', 1)[1].splitlines():
                print(f'{args.source}:{warning}', file=sys.stderr)
        print(f'{output}: {len(data)} bytes, load at 0x{BASE:08X}')
        return 0
    except (AssemblyError, OSError, UnicodeError) as exc:
        print(f'{args.source}:{exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
