# -*- coding: utf-8 -*-
"""A small 32-bit x86 interpreter for checking hand-made patches of RADICALDREAMERS.exe (tests/rd_name_check.py) and
CHRONOCROSS.exe (tests/cc_name_check.py): loads the PE's sections, runs the integer instructions those functions use
(ALU with adc/sbb, mov/movzx/lea, shifts, imul, div, cmov, jcc, call/ret, push/pop), and stops at given addresses. Anything else raises, so an unknown instruction never passes
silently. No fs segment: start a function after its SEH prologue and stop before its epilogue."""
import struct

R32 = ['eax', 'ecx', 'edx', 'ebx', 'esp', 'ebp', 'esi', 'edi']
M32 = 0xFFFFFFFF


class Fault(Exception):
    pass


class Mem:
    def __init__(self):
        self.regions = []                  # [start, end, bytearray]
        self.last = None

    def add(self, start, data):
        self.regions.append([start, start + len(data), bytearray(data)])
        return start

    def find(self, a, n):
        r = self.last
        if r and r[0] <= a and a + n <= r[1]:
            return r
        for r in self.regions:
            if r[0] <= a and a + n <= r[1]:
                self.last = r
                return r
        raise Fault('memory %08X (%d bytes) is not mapped' % (a, n))

    def read(self, a, n):
        r = self.find(a, n)
        return int.from_bytes(r[2][a - r[0]:a - r[0] + n], 'little')

    def write(self, a, n, v):
        r = self.find(a, n)
        r[2][a - r[0]:a - r[0] + n] = (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little')

    def bytes(self, a, n):
        r = self.find(a, n)
        return bytes(r[2][a - r[0]:a - r[0] + n])


def load_pe(path, mem):
    b = open(path, 'rb').read()
    pe = struct.unpack_from('<I', b, 0x3C)[0]
    assert b[pe:pe + 4] == b'PE\0\0'
    nsec, optsz = struct.unpack_from('<H', b, pe + 6)[0], struct.unpack_from('<H', b, pe + 20)[0]
    base = struct.unpack_from('<I', b, pe + 24 + 28)[0]
    sec = pe + 24 + optsz
    for k in range(nsec):
        name, vsz, va, rsz, rptr = struct.unpack_from('<8sIIII', b, sec + 40 * k)
        size = (max(vsz, rsz) + 0xFFF) & ~0xFFF
        data = bytearray(size)
        data[:rsz] = b[rptr:rptr + rsz]
        mem.add(base + va, data)
    return base


class CPU:
    def __init__(self, mem):
        self.mem = mem
        self.r = [0] * 8
        self.eip = 0
        self.CF = self.ZF = self.SF = self.OF = False
        self.cache = {}
        self.steps = 0

    # registers
    def get(self, i, n):
        if n == 4:
            return self.r[i]
        if n == 2:
            return self.r[i] & 0xFFFF
        return self.r[i] & 0xFF if i < 4 else (self.r[i - 4] >> 8) & 0xFF

    def set(self, i, n, v):
        if n == 4:
            self.r[i] = v & M32
        elif n == 2:
            self.r[i] = (self.r[i] & 0xFFFF0000) | (v & 0xFFFF)
        elif i < 4:
            self.r[i] = (self.r[i] & 0xFFFFFF00) | (v & 0xFF)
        else:
            self.r[i - 4] = (self.r[i - 4] & 0xFFFF00FF) | ((v & 0xFF) << 8)

    def push(self, v):
        self.r[4] = (self.r[4] - 4) & M32
        self.mem.write(self.r[4], 4, v)

    def pop(self):
        v = self.mem.read(self.r[4], 4)
        self.r[4] = (self.r[4] + 4) & M32
        return v

    # operands: ('r', i) or ('m', base, index, scale, disp)
    def ea(self, o):
        a = o[4]
        if o[1] is not None:
            a += self.r[o[1]]
        if o[2] is not None:
            a += self.r[o[2]] * o[3]
        return a & M32

    def rd(self, o, n):
        return self.get(o[1], n) if o[0] == 'r' else self.mem.read(self.ea(o), n)

    def wr(self, o, n, v):
        if o[0] == 'r':
            self.set(o[1], n, v)
        else:
            self.mem.write(self.ea(o), n, v)

    # flags
    def f_res(self, res, n):
        bits = 8 * n
        self.ZF = res == 0
        self.SF = bool(res >> (bits - 1))

    def f_add(self, a, b, n):
        bits, mask = 8 * n, (1 << 8 * n) - 1
        s = a + b
        res = s & mask
        self.CF = s > mask
        sa, sb, sr = a >> (bits - 1), b >> (bits - 1), res >> (bits - 1)
        self.OF = sa == sb and sr != sa
        self.f_res(res, n)
        return res

    def f_sub(self, a, b, n):
        bits, mask = 8 * n, (1 << 8 * n) - 1
        res = (a - b) & mask
        self.CF = a < b
        sa, sb, sr = a >> (bits - 1), b >> (bits - 1), res >> (bits - 1)
        self.OF = sa != sb and sr != sa
        self.f_res(res, n)
        return res

    def f_logic(self, res, n):
        self.CF = self.OF = False
        self.f_res(res, n)
        return res

    def cond(self, c):
        v = [self.OF, self.CF, self.ZF, self.CF or self.ZF, self.SF, None, self.SF != self.OF,
             self.ZF or self.SF != self.OF][c >> 1]
        if v is None:
            raise Fault('parity condition')
        return (not v) if c & 1 else v

    # decoding
    def modrm(self, a):
        b = self.mem.read(a, 1)
        mod, reg, rm = b >> 6, (b >> 3) & 7, b & 7
        a += 1
        if mod == 3:
            return ('r', rm), reg, a
        base, index, scale, disp = rm, None, 1, 0
        if rm == 4:
            sib = self.mem.read(a, 1)
            a += 1
            scale, idx, base = 1 << (sib >> 6), (sib >> 3) & 7, sib & 7
            index = None if idx == 4 else idx
            if base == 5 and mod == 0:
                base = None
                disp = struct.unpack('<i', self.mem.bytes(a, 4))[0]
                a += 4
        elif rm == 5 and mod == 0:
            base = None
            disp = struct.unpack('<i', self.mem.bytes(a, 4))[0]
            a += 4
        if mod == 1:
            disp = struct.unpack('<b', self.mem.bytes(a, 1))[0]
            a += 1
        elif mod == 2:
            disp = struct.unpack('<i', self.mem.bytes(a, 4))[0]
            a += 4
        return ('m', base, index, scale, disp), reg, a

    def s8(self, a): return struct.unpack('<b', self.mem.bytes(a, 1))[0]
    def s32(self, a): return struct.unpack('<i', self.mem.bytes(a, 4))[0]
    def u16(self, a): return self.mem.read(a, 2)
    def u32(self, a): return self.mem.read(a, 4)

    def decode(self, a0):
        a = a0
        osz = 4
        op = self.mem.read(a, 1)
        if op == 0x66:
            osz = 2
            a += 1
            op = self.mem.read(a, 1)
        a += 1
        if op == 0x0F:
            op2 = self.mem.read(a, 1)
            a += 1
            if 0x80 <= op2 <= 0x8F:
                return ('jcc', op2 & 15, (a + 4 + self.s32(a)) & M32), a + 4
            if 0x40 <= op2 <= 0x4F:
                o, reg, a = self.modrm(a)
                return ('cmov', op2 & 15, reg, o, osz), a
            if op2 in (0xB6, 0xB7):
                o, reg, a = self.modrm(a)
                return ('movzx', reg, o, 1 if op2 == 0xB6 else 2, osz), a
            if op2 == 0x1F:                  # nop r/m (the long NOP compilers use for alignment)
                o, reg, a = self.modrm(a)
                return ('nop',), a
            raise Fault('0F %02X at %08X' % (op2, a0))
        if op < 0x40 and (op & 7) < 6:
            alu = op >> 3
            form = op & 7
            if form < 4:
                o, reg, a = self.modrm(a)
                n = 1 if form in (0, 2) else osz
                return ('alu', alu, n, form >= 2, o, reg), a
            n = 1 if form == 4 else osz
            imm = self.mem.read(a, n)
            return ('alui', alu, n, ('r', 0), imm), a + n
        if 0x40 <= op <= 0x4F:
            return ('incdec', op >= 0x48, op & 7, osz), a
        if 0x50 <= op <= 0x57:
            return ('push_r', op & 7), a
        if 0x58 <= op <= 0x5F:
            return ('pop_r', op & 7), a
        if op == 0x68:
            return ('push_i', self.u32(a)), a + 4
        if op == 0x6A:
            return ('push_i', self.s8(a) & M32), a + 1
        if op == 0x6B:
            o, reg, a = self.modrm(a)
            return ('imul3', reg, o, self.s8(a), osz), a + 1
        if 0x70 <= op <= 0x7F:
            return ('jcc', op & 15, (a + 1 + self.s8(a)) & M32), a + 1
        if op in (0x80, 0x81, 0x83):
            o, reg, a = self.modrm(a)
            if op == 0x80:
                return ('alui', reg, 1, o, self.mem.read(a, 1)), a + 1
            if op == 0x81:
                return ('alui', reg, osz, o, self.mem.read(a, osz)), a + osz
            return ('alui', reg, osz, o, self.s8(a) & ((1 << 8 * osz) - 1)), a + 1
        if op in (0x84, 0x85):
            o, reg, a = self.modrm(a)
            return ('test', 1 if op == 0x84 else osz, o, ('r', reg)), a
        if op in (0x88, 0x89, 0x8A, 0x8B):
            o, reg, a = self.modrm(a)
            n = 1 if op in (0x88, 0x8A) else osz
            return ('mov', n, o, ('r', reg)) if op in (0x88, 0x89) else ('mov', n, ('r', reg), o), a
        if op == 0x8D:
            o, reg, a = self.modrm(a)
            return ('lea', reg, o), a
        if op == 0x90:
            return ('nop',), a
        if op in (0xA1, 0xA3):               # mov eax,[moffs32] / mov [moffs32],eax
            m = ('m', None, None, 1, self.u32(a))
            return ('mov', osz, ('r', 0), m) if op == 0xA1 else ('mov', osz, m, ('r', 0)), a + 4
        if op == 0x99:
            return ('cdq',), a
        if 0xB0 <= op <= 0xB7:
            return ('mov', 1, ('r', op & 7), ('i', self.mem.read(a, 1))), a + 1
        if 0xB8 <= op <= 0xBF:
            return ('mov', osz, ('r', op & 7), ('i', self.mem.read(a, osz))), a + osz
        if op == 0xC1:
            o, reg, a = self.modrm(a)
            if reg not in (4, 5, 7):
                raise Fault('C1 /%d at %08X' % (reg, a0))
            return ('shift', reg, o, self.mem.read(a, 1), osz), a + 1
        if op == 0xD1:                       # shl / shr / sar r/m, 1
            o, reg, a = self.modrm(a)
            if reg not in (4, 5, 7):
                raise Fault('D1 /%d at %08X' % (reg, a0))
            return ('shift', reg, o, 1, osz), a
        if op == 0xC2:
            return ('ret', self.u16(a)), a + 2
        if op == 0xC3:
            return ('ret', 0), a
        if op in (0xC6, 0xC7):
            o, reg, a = self.modrm(a)
            n = 1 if op == 0xC6 else osz
            return ('mov', n, o, ('i', self.mem.read(a, n))), a + n
        if op == 0xE8:
            return ('call', (a + 4 + self.s32(a)) & M32), a + 4
        if op == 0xE9:
            return ('jmp', (a + 4 + self.s32(a)) & M32), a + 4
        if op == 0xEB:
            return ('jmp', (a + 1 + self.s8(a)) & M32), a + 1
        if op == 0xF7:
            o, reg, a = self.modrm(a)
            if reg == 6:
                return ('div', o, osz), a
            if reg == 0:
                return ('test', osz, o, ('i', self.mem.read(a, osz))), a + osz
            raise Fault('F7 /%d at %08X' % (reg, a0))
        if op == 0xFE:
            o, reg, a = self.modrm(a)
            if reg > 1:
                raise Fault('FE /%d at %08X' % (reg, a0))
            return ('incdec_m', reg == 1, o, 1), a
        if op == 0xFF:
            o, reg, a = self.modrm(a)
            if reg == 4:
                return ('jmp_m', o), a
            if reg == 2:
                return ('call_m', o), a
            if reg == 6:
                return ('push_m', o), a
            raise Fault('FF /%d at %08X' % (reg, a0))
        raise Fault('opcode %02X at %08X' % (op, a0))

    def val(self, o, n):
        return o[1] & ((1 << 8 * n) - 1) if o[0] == 'i' else self.rd(o, n)

    def step(self):
        ins = self.cache.get(self.eip)
        if ins is None:
            ins = self.cache[self.eip] = self.decode(self.eip)
        i, nxt = ins
        self.steps += 1
        k = i[0]
        self.eip = nxt
        if k == 'mov':
            self.wr(i[2], i[1], self.val(i[3], i[1]))
        elif k == 'movzx':
            self.set(i[1], i[4], self.rd(i[2], i[3]))
        elif k == 'lea':
            if i[2][0] != 'm':
                raise Fault('lea of a register')
            self.set(i[1], 4, self.ea(i[2]))
        elif k in ('alu', 'alui'):
            if k == 'alu':
                _, alu, n, to_reg, o, reg = i
                dst, src = (('r', reg), o) if to_reg else (o, ('r', reg))
                b = self.rd(src, n)
            else:
                _, alu, n, dst, b = i
            a = self.rd(dst, n)
            if alu == 0:
                res = self.f_add(a, b, n)
            elif alu in (5, 7):
                res = self.f_sub(a, b, n)
            elif alu == 1:
                res = self.f_logic(a | b, n)
            elif alu == 4:
                res = self.f_logic(a & b, n)
            elif alu == 6:
                res = self.f_logic(a ^ b, n)
            elif alu in (2, 3):                  # adc / sbb: the carry flag goes in
                bits, mask, c = 8 * n, (1 << 8 * n) - 1, int(self.CF)
                if alu == 2:
                    res = (a + b + c) & mask
                    self.CF = a + b + c > mask
                    self.OF = bool(((a ^ res) & (b ^ res)) >> (bits - 1) & 1)
                else:
                    res = (a - b - c) & mask
                    self.CF = a < b + c
                    self.OF = bool(((a ^ b) & (a ^ res)) >> (bits - 1) & 1)
                self.f_res(res, n)
            else:
                raise Fault('alu %d' % alu)
            if alu != 7:
                self.wr(dst, n, res)
        elif k == 'test':
            self.f_logic(self.rd(i[2], i[1]) & self.val(i[3], i[1]), i[1])
        elif k in ('incdec', 'incdec_m'):
            if k == 'incdec':
                o, n = ('r', i[2]), i[3]
            else:
                o, n = i[2], i[3]
            cf = self.CF
            v = self.rd(o, n)
            res = self.f_sub(v, 1, n) if i[1] else self.f_add(v, 1, n)
            self.CF = cf
            self.wr(o, n, res)
        elif k == 'push_r':
            self.push(self.r[i[1]])
        elif k == 'pop_r':
            v = self.pop()
            self.r[i[1]] = v
        elif k == 'push_i':
            self.push(i[1])
        elif k == 'push_m':
            self.push(self.rd(i[1], 4))
        elif k == 'imul3':
            _, reg, o, imm, n = i
            a = self.rd(o, n)
            if a >> (8 * n - 1):
                a -= 1 << 8 * n
            p = a * imm
            res = p & ((1 << 8 * n) - 1)
            sres = res - (1 << 8 * n) if res >> (8 * n - 1) else res
            self.CF = self.OF = sres != p
            self.set(reg, n, res)
        elif k == 'jcc':
            if self.cond(i[1]):
                self.eip = i[2]
        elif k == 'cmov':
            if self.cond(i[1]):
                self.set(i[2], i[4], self.rd(i[3], i[4]))
        elif k == 'jmp':
            self.eip = i[1]
        elif k == 'jmp_m':
            self.eip = self.rd(i[1], 4)
        elif k == 'call':
            self.push(nxt)
            self.eip = i[1]
        elif k == 'call_m':
            t = self.rd(i[1], 4)
            self.push(nxt)
            self.eip = t
        elif k == 'ret':
            self.eip = self.pop()
            self.r[4] = (self.r[4] + i[1]) & M32
        elif k == 'shift':
            _, sub, o, cnt, n = i
            cnt &= 31
            if cnt:
                v = self.rd(o, n)
                bits = 8 * n
                if sub == 4:
                    self.CF = bool((v >> (bits - cnt)) & 1)
                    res = (v << cnt) & ((1 << bits) - 1)
                elif sub == 7:                   # sar: the sign bit fills in
                    self.CF = bool((v >> (cnt - 1)) & 1)
                    sv = v - (1 << bits) if v >> (bits - 1) else v
                    res = (sv >> cnt) & ((1 << bits) - 1)
                else:
                    self.CF = bool((v >> (cnt - 1)) & 1)
                    res = v >> cnt
                self.f_res(res, n)
                self.wr(o, n, res)
        elif k == 'div':
            _, o, n = i
            if n != 4:
                raise Fault('16-bit div')
            d = self.rd(o, 4)
            if d == 0:
                raise Fault('divide by zero')
            num = (self.r[2] << 32) | self.r[0]
            q, rem = divmod(num, d)
            if q > M32:
                raise Fault('divide overflow')
            self.r[0], self.r[2] = q, rem
        elif k == 'cdq':
            self.r[2] = M32 if self.r[0] >> 31 else 0
        elif k == 'nop':
            pass
        else:
            raise Fault(k)

    def run(self, stops, limit=10000):
        n = 0
        while self.eip not in stops:
            self.step()
            n += 1
            if n > limit:
                raise Fault('no stop after %d steps (eip %08X)' % (limit, self.eip))
        return self.eip
