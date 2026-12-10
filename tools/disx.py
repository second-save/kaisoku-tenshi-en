"""disx.py ADDR N: disassemble N instructions of the EXE (text at 0x80010000) with capstone (.venv)."""
import sys, capstone
exe=open('work/disc/SLPS_015.53','rb').read()
base=0x80010000-0x800  # exe header 0x800, text at 0x80010000
md=capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32|capstone.CS_MODE_LITTLE_ENDIAN)
a=int(sys.argv[1],16); n=int(sys.argv[2])
for i in md.disasm(exe[a-base:a-base+4*n], a): print('%08x %s %s'%(i.address,i.mnemonic,i.op_str))
