import subprocess
NG = r"D:/ms_xsp/s04_crosscheck_20261017/Spice64/bin/ngspice_con.exe"
DECK = """* 1uH RX transient Q/cin2 sweep: Q={q} CIN2={cin2}p CT1={ct1}p
VMOD mod 0 PULSE(0 1 0 1n 1n 25u 50u)
BSIG src 0 V=0.0096*(1+0.5*v(mod))*sin(2*pi*31meg*time)
RSRC src input 50
CIN1 input b1 1n
VSUP vcc 0 9
RBT1 vcc b1 22k
RBB1 b1 0 4.7k
Q1 c1 b1 e1 2N3904
REU1 e1 eb1 33
REB1 eb1 0 220
CEB1 eb1 0 330p
RL1 c1 ln1 {rq}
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
CBUF1 c2 bb 100p
RBTB1 vcc bb 10k
RBBB1 bb 0 10k
QBUF1 vcc bb ee 2N3904
REBUF1 ee 0 470
COBUF1 ee rf 1n
RRF1 rf 0 1000
RCONNECT rf an 0.1
XDET an det BAT85
RDET1 det 0 4700
CDET1 det 0 100p
RFILT1 det env 4700
CFILT1 env 0 100p
.SUBCKT BAT85 1 2
D1 1 2 BAT85
R1 1 2 5.416E+7
.MODEL BAT85 D(IS=2.076E-7 N=1.023 BV=33 IBV=10E-6 RS=2.326 CJO=1.21E-11 VJ=0.1319 M=0.2904 EG=0.69 XTI=2)
.ENDS
.model 2N3904 NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)
.options method=trap reltol=1e-4 trtol=3 abstol=1p vntol=1u temp=27 tnom=27
.control
tran 0.5n 400u 350u 0.5n
wrdata sw.dat v(env)
quit
.endc
.end
"""
def run(q,cin2,ct1):
    # Q = XL/R  -> R = 2*pi*31e6*1e-6/Q
    rq = 2*3.14159265*31e6*1e-6/q
    open("sw.cir","w").write(DECK.format(q=q,cin2=cin2,ct1=ct1,rq=f"{rq:.4f}"))
    subprocess.run([NG,"-b","sw.cir"],capture_output=True)
    v=[]
    for line in open("sw.dat"):
        p=line.split()
        if len(p)>=2: v.append(float(p[1]))
    return max(v)-min(v)
print("   Q   | XL/R  | CIN2=3.3p | CIN2=4.4p | 4.4/3.3")
for q in [20,25,30,45,60,100]:
    a=run(q,3.3,9); b=run(q,4.4,8)
    print(f"{q:>5} | {2*3.14159265*31e6*1e-6/q:5.1f}Ω | {a:9.3f} | {b:9.3f} | {b/a:5.2f}")
