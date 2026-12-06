import subprocess
NG = r"D:/ms_xsp/s04_crosscheck_20261017/Spice64/bin/ngspice_con.exe"
HDR = """* steady carrier: A={a}V Q={q} CIN2={cin2}p CT1={ct1}p
VSUP vcc 0 9
BSRC src 0 V={a}*sin(2*pi*31meg*time)
RSRC src input 50
CIN1 input b1 1n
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
.options method=gear reltol=1e-5 trtol=2 abstol=1p vntol=1u temp=27 tnom=27
.control
tran 0.25n 60u 50u 0.25n
wrdata st.dat v(env)
quit
.endc
.end
"""
def rq_of(q): return 2*3.14159265*31e6*1e-6/q
def vdet(q,cin2,ct1,a):
    open("st.cir","w").write(HDR.format(a=a,q=q,cin2=cin2,ct1=ct1,rq=f"{rq_of(q):.4f}"))
    subprocess.run([NG,"-b","st.cir"],capture_output=True)
    v=[float(l.split()[1]) for l in open("st.dat") if len(l.split())>=2]
    return sum(v[-200:])/200.0
CT={2.2:10.22,3.3:9.24,4.4:8.29,8.2:5.26}
print(f"{'Q':>4} {'CIN2':>5} {'Vdet@9.6mV':>11} {'Vdet@14.4mV':>12} {'包络Vpp':>8} {'v2=9x':>7}")
for q in [20,30,45]:
    for c in [2.2,3.3,4.4,8.2]:
        lo=vdet(q,c,CT[c],0.0096); hi=vdet(q,c,CT[c],0.0144)
        e=hi-lo
        print(f"{q:>4} {c:>5} {lo:>11.4f} {hi:>12.4f} {e:>8.4f} {9*e:>7.2f}")
