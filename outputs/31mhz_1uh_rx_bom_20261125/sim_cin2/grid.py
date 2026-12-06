import subprocess, os, re
NG = r"D:/ms_xsp/s04_crosscheck_20261017/Spice64/bin/ngspice_con.exe"
DECK = """* 1uH RX tank AC: CIN2={cin2}p CT1={ct1}p
VSUP vcc 0 9
VAC in 0 DC 0 AC 1
RS in input 50
CIN1 input b1 1n
RBT1 vcc b1 22k
RBB1 b1 0 4.7k
Q1 c1 b1 e1 2N3904
REU1 e1 eb1 33
REB1 eb1 0 220
CEB1 eb1 0 330p
RL1 c1 ln1 4.33
L1 ln1 vcc 1u
CFIX1 c1 vcc 10p
CT1 c1 vcc {ct1}p
CIN2 c1 b2 {cin2}p
RBT2 vcc b2 22k
RBB2 b2 0 4.7k
Q2 c2 b2 e2 2N3904
RC2 vcc c2 1000
REU2 e2 eb2 33
REB2 eb2 0 220
CEB2 eb2 0 330p
.model 2N3904 NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)
.options temp=27 tnom=27
.control
ac lin 1201 26meg 36meg
wrdata ac.dat mag(v(c1)) mag(v(b2))
quit
.endc
.end
"""
def run(cin2, ct1):
    open("g.cir","w").write(DECK.format(cin2=cin2, ct1=ct1))
    subprocess.run([NG,"-b","g.cir"],capture_output=True)
    f=[];a=[];b=[]
    for line in open("ac.dat"):
        p=line.split()
        f.append(float(p[0])); a.append(float(p[1])); b.append(float(p[3]))
    return f,a,b
def peak(f,a):
    i=max(range(len(a)),key=lambda k:a[k]); return f[i],a[i]
def at(f,v,target):
    return v[min(range(len(f)),key=lambda k:abs(f[k]-target))]

res={}
for cin2 in [3.3,4.4,2.2,4.7,8.2]:
    row=[]
    for ct1 in [4,5,6,7,8,9,10,12,14,16,20]:
        f,a,b=run(cin2,ct1)
        fp,ap=peak(f,a)
        row.append((ct1,fp,ap,at(f,b,31e6)))
    res[cin2]=row
    print(f"CIN2={cin2}pF")
    for ct1,fp,ap,b31 in row:
        print(f"  CT1={ct1:>4}p  peak={fp/1e6:6.3f}MHz  |v(c1)|peak={ap:7.1f}  |v(b2)|@31M={b31:6.3f}")
