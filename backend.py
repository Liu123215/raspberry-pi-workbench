#!/usr/bin/env python3
"""Personal Raspberry Pi workbench; stdlib only. Run with python3 backend.py."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, quote, unquote
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from pathlib import Path
from http.cookies import SimpleCookie
import copy
import hmac
import json
import math
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
import fan_control
import update_service
# Compatibility with the original 1.0 updater, which downloads only four files.
# Its first update to 2.0 may not include these two modules; use the exact
# embedded release copies until the 2.0 updater installs the standalone files.
import base64
import importlib
import sys
import types
import zlib
_EMBEDDED_MODULES = {'workbench_extra': 'c-qBTTW{RP6@K4eF;yQ(wkv97*{&@>1yU(_D3ZvqleU1e5GZn1%Pg0}l0#i02#Dc2HVi9q5j&|XwUHaU4cc06o77I?sQxqJuJqKukaK2+T#~z5tz83E5bRvfea`s~JvKHr%lwFkmg`f8c+9pu(r`UmB@t(#wTuHAuDCWOmhX^&t<sRNfQA-#;i5S<Hdb-l0Sh@<vLbr+bUI^EI*OVxcfD*DF9jj9X%tl&A#0Ps;!V$8B5L~rOyx!#da!PW^w%+sc)Aa(z}+t#p<&3v^uXH}Uw;+nDZh6k=2t2g=jY$LL}ti_hRQ|Sv|wa5S)1wxnIPIPS=d^lzTG6Ri33%l1x?1;fTI^&o5vxX!O86G9GSJ+U=O_FuvOn<mNVeiT(-4YdE=E|Exvu>_4!xkK%_I|M`W^g>a_Z)R2<qMK%RLkR1X>BRbitUO*5t|1pZvuhGpWz|E^D@YG42{k6iGk<=a%pOX$VWz)g?(V#OdoC8ulW&q`AG2d<AO`Gw`hR2WXzI-l-#?p*Kw{x_XZt{psme6YXO-QUv;aRZ$ULJOt~C`R2(Wi?XiP;<%5bfZOU3ASU7W&k-f)6`Jv+?l`%dGw<4{E*Bsp?QOO9$O`z>$jpRaIn4Das6evKzP&Q5WKFBVQRNvpEFp5pvGGe`8=d_T2TzCZ?*9*$O|tcYKpN>Njru>^yvyb0n3IE_le7awiPZ@bVbCe<(Ptq4UffjERME9lZnL!&_iX1>z}{c8&8Ov*&(oUwueTJ*4wD4ZuIC3w&lUsTZdQn5BHuOeY)5E`=67Ko*aGrpU#I5lsUndvB&eA``xR~{6K0Z(t;SMc$C|y74?VvH7`r&;r)VNLke#!B_`j5=SCbnG4M?|Zb)rNSnD8q|J%t#M-j85Xg8STZPqVicY80{zXOsc4}X{Je4(UsIc-P4YN6h9Eb5-4&1qO74*Y{5zOtDQ>cuo$<l%bpM1+nBOnBd1c_Sl@@|actnbFZVGzeb`87MGu0BK1oDppdRVKs8!!&4Clii<dbwKj9yhD)7nz0KV=-RyCrYc>rynZG3LGeiUBzzq%EfcX&Jr;EIS%yAVKrH?dp5{f5MmL{}82_Sz{M;Fs7Y0>o=&uT9@7FnAnI=XUgAyutj#fi|nZrTuykPaN(FpP!i$y%*e-;^N)uNJD74smTM>-U1B3S|xKi+d)#XI+X2vi4Slm>^(rRT5Q^p_0MSC}bj5bWP+Iq$d&%)p7xW^MWwqfMA`Er&7w7?oLxaZVEa$#$UnIL@JPkWj3A=$v8cwz4J~sKPi#OT%6q6lG!;Y*D)plvGiWngM@}$jJ#21W{9#$;nAe@j;T7Ss`8jg*C5WKQ4?WuefQ|@{c`dtWWpX`F~iu`7qn%Up$${-p<a@=0a0jM0fK`?7V{wHGjD}4cm&@NEX+*R3f@zhQoa<MIVam3O#S7Z?q8lJS05zXf9%|T-2K~KB{TJMk=1VDqv%BzjN$;%$M6`VtBbuj%Q;0+0UjXG|1l=ze63b{2~p}$kxo_A$ZDm6@;J>^Aj(7eKq*Bzk_NAO0FhVdB4_%*xHXJ|*~FzZcu`TY@I0j*N>yj~TJq#yg;G^~UNSI>lmsKOk*g|cIOU8`ymj)!ES?|s3XiUBCBNNAFYSIK3$9kIZ^}zj5MkfEq){mh`U+=SoY2KHs!uVO&YpHCzB;`Z(dtl|<5w(CU?A~~ixR0i_^SAU^go)iHx9nrO+L7q?0wT0kIJTq)0Gqm)q9=7C=8M<Kq`M#C|QE5$5#)ZU4tIujh~fxt-8D^U61{guB|P>^Rpt-=x5Y0S3@YmnOv2Avk&xa=k}w{&C7_}Ki)dn-zg%y4UM&+#-n9baaIjy8aM+m7C?Zi#F}Z}V~SJxSVJI#_?5-N*|lr~2_Pz<VHI&2APUh6A}JP`tCrW&k#tpc5~6RIdCdYfOOcG17pChdnj@$>3i?H9`jd4|GQ&#e7=?#iFOX~GQlXHj-vI*y8vhWmlz0_#Qz^JmwqX#o05;K%Kknhp6eJ#dL0TMcO!gfa1{yO}tSG7+gJ%_36z<oS*12fl6=F^MdBI)*RR_zq`08LfZq!<gBaEwDLtcu+6mTk}so^D<ZfKlw%Y%_)iV>F4NPuI<!~wF0zER9^u$e}({9=;DB|MtYrKMo*l|S2d#%=Kp!BjWJ=LdIuHT@`&t>*)s%O0^0pG51>h_-F+A(ioQ5L7?`HyTHzx`M=!_pxAwu9b1i8T7sbBlrp3AXg?lwj2$T;avunwY)wd#$&}D$3Cu1)#M4EjR)W*0p&-Rt5*f2iTipW#Y-4VG&N{6gb}gd^4Y2o0hNF~9e<Ug;**J*(l9g@#?L_;F<sv*MNaBzxUM89hQMNf#~~#u^%@fYAKO*n+r@B!o_kQVptL|xHQ+jG8*&N%vLR&GKr=?p*gIRvjeCW>E%5+KAZg~lSTw2KT9h)W*a$`sOcp$MJWig;L<$DN=RW21KzUO5KCfMJ|DT6nJ<y<0oPs{_gc4QMRPrk%XHiwvH%eV=avn@iOiZ5oiCKgHCa2HU&QDHQfjfb57~@yQtThnDH!L^&@`>X&OjCS3)I-qMa`bbP=T8}Z;GqP)#dR!pHkZgc1iTaCS1~P(6>($~XrWq<dwYj__q*F)cXqx7l$KoisC(ma=l#q7{qE-BqbJGL>z&Wv?|k+^9w-5hj5&q|vR%l@Q!lI1JMBi~P5k%<3KSMaX&xZD@ZC^y=ujk=GgY>)%r%Nhq?VnBp99#I#>mW&T;AzC{8QNgFVU!~qUx%oR%M9%{L=iJa{|+fRS{BfGWRa11?Rv4uxhFaSSM!)*r;aT&<)x5z*@eQD3}dNRLLy!eJT>xMcTm1D6fwI%hP{cc(FP*C>hqP$3m2T%rauanKCK^;FRK+%Rtx*O^Gj}>0YsJ%Jl5|Jp~#T;Fm&MenK$!c|K>iOWAOc{rgbX%L+)58pXd1i8@y$ae!S@r1+OgUAeI33s*>&5b7cNL2|6o7`<e5Z~wdV?X7ajvix;@MKYEcz>qC%?E4}QA`)9c=1OLB1<3<)8_Kt{{Z;3af5@kQ_-y;|-c4zn?iX9htq+qAwhkYqE$oXFM;1I!F|7S>#V~I-Sq!Bv%E@0o?LPgi^M@-(cW<3sB)<p36JIX', 'extras_v2': 'c-qApYj51R@w);42Ns1PDOoG)ILQT@Y>J*Q#kIL!g4%7-8jFQi;(B$KL{+5xxWNCtGec4$C9NH_1?m8?M9vK7J;RanvKEbEzerKdSedBZj0rhoa@VT7fZrm$<_dndo4OGxm$0XH4NtPXx`M~N<c9~_MwBc|6vtPVYl`+=1N|y03s}P;MZU3cU*Og3v`qmUal`-Ba;Yo;tcsdfhX;oT-~aynBU=(myb~o4Bldy?aUs&A2=Gzvl7`b$ogd$d=6b`cbQc^R{Pg+k6JU0%$A9?=Bnu;?dG_hAU)Cc4yMK6)@hw~9a#$rO54<OBp`yj%0fQga+?yx-X}D^eiu4J5C7BFE;`#+c<S0fuYsK$W2%HH#X&JO?d;B(tB29(grMy-w{CxhgX+$$)e@lv%({nUF$S~9KdE4ZQ8%A#s(c&N%ae1BPO<04HDkYZ}O$$)`E|+R8uFY#HGQOOP@8)yEk1A_Wj1ht;v*)06SPpuKn9kLLk?dJp)-ogx;D}1L4PPfR&GY3Sl0xzb7YFidVnW904wwjm>Wt0B8<!DKUtJ_A_jKCHz5_u-bHA?Ia>JX@6aTmDPv@V1W*Z?2o>Y>73Roo+16bbVDKlo5?_jk$-sTmEqZKGwm{b|dE5)yPBP}^41S^u}io+9N*A17TRF+6)kTn-FVrf$0NgK`x0>IUdvrQvzC2wL)FW)kCUvtAVah6vsghOX+3x1>~O#d^*)Ls`PQb-u1I?knL%bvi&2o43~bf0f{1IOKxx9vM|pzRcF&?LULhb-hWucS(<lv|gOs)-ot)xdzT{c%B(s{DorGZy4k|GZ7|f@k<dYl#Ab;akT2_qMvO#BCLLQfjWRxU!6gmf71}?HI<tD{yiPPOqarFbFX^Hqih25cPl{92u(@5KtjU<f&(}p61twepM!AU4Vlv+2zVP8yo|c06YeE!@xiV{;BSXfG}ePa5+43D;gw+>P4W-<C9mf=8M$;YL6UZj~w<V6%}Z_<>Ot=F$#Ol?-!%M1j-~CY(^3B2u}kSaDM`<AZS>{%Nl$Qe2ZR7ULsXkN+Gbw6LNXI-Zq@CH}?uv_An`_=I>I|U4hW#Bmbe8mw}D|AhaAsg%#DpMA4XxsEWKoZFRtUC5ZMPX&~@OgYLV8UYt?B8wLBApp26mYHSwjSLfiQ;EnR!QLhA3Fqia17S&H+Q?u!_M~hAp=%5E40HJraTMx_*`Du-Y#%Hb8b)Ok3uCVSS02r>~se<*MXtbK*#72)+loyLSk$vrgaA7ruSx9SQVPt&hQlkb5;Rw}A8$PHYy%I)PWiT0_1IGAYXw<1)8X>i^^?LvaC~?0|@<(0m7=*6I8b@zO-6o+iDiR(en!_!c5-KTNZ#RLh>1z%N#)hHcG`RsgB^yc&kKuN31AIT=fk^MuSU`y@2xb%scgVH$>IXL0j@EH7gqySXOJ^Hi2y>)8=k!Lj5Hg`Y;kZY}u2e5RV<+?ZjGY+%DLw5|9&YYeU6<J&#dK3&?;SnvQ0TDVdJh_axE%zb!|@Q;+4`_F>g~yWaQ362D_KE$^CejZ4V0u>Xk0w6*WGI8>W~W14|V2VU=$6?!noQPa%tUCB3Y-Pn%N-D3@XWDVC#v>vgidF5;LiOF)9YqEd^_6{%-P=PjF+B`+~A}*eM|zrY^hTWiQmJ3DZ6=uR32q4PJU0Ta7F`1p_92JGYt6R*P|Z9ys08o-=ZsNnqM};Ud0g@yUptt};XedHV{z?Api?wqHwzB)W<V4AK>5gg;q&qWwMQ4lLvKqwm=6vMV%L+C%UCIlDwwR*`Mv2;LMS1lN!K0p>C|>|b}0+YQSdT(Z+v$%%g0mOs-6cc7Ni<*FkklN;{Pg4=&$>A81%xOz(N-0Wpt<Z5p%0wUJ8AvG1e(saRVPQe$OBnMjk?KliR-qoaa*4B8<I-RqQBWnnV7`QGwF@enrr4{Htkow}W-W~yMb(}c=j}_cz@~k`6ZIYle@Pb-^hREn#K&#ldKpKc)E3eTFKrtgoSR26gwDE#&l^Mdr_<o{KH%g=z)Z*K@T|y*SIGMkEg-dlT(;Y8)cM%PCO4WEi{sv_t5bo9SPDn*V0YYmbtMzYnA|-@GHo6E66?bkF#&GtNgN;~XSjH6a<Hg07@I10b!quuarwzfcMxP6fj90-1-{Aj;Q6P5VF>-57H1e*pdd+&f4RufwPKj)Xr;<k5uC5fIA5rD0HI#ozCqDFaElwf46knU9k&7w}gOiy40XMHtBRxYCty-Rf-=S6~I#eK%?y&s;f%PZ{w4r#F-mgonSGHRjFb9nb@f|&bR)u;Mtf)BHz&dF8SiC;fH!igkm^y=tvoFDeKReL#Dx848%HjzQDTNMM#H9btr^5or1F<ECNP#n>t^=1f=Qw7Q>Ph3gV>160n~}NWAZF&M-CizUydZ*cT8K8=7D>b7RFp5)>rC8MzoUj=`EpJ_L2s***AXfMJf{|wbg!4UJ18;w-1p2N4q^mT5w@5HndXLJnOEVP*RN0C%q-S15*c19P0Uj^V;jJ{_V?-F=gU5!b_tkvezTn5X(DD(B@A`UAok#K!y%V)8g7AhplB&>Cjqyh2h<f#MEjyBIk<c#CyZj9(hI?_fo;8zO)$T~?|j?5gL2S^?Ro2RQ#&vy;WPFYx`{Hm>rvwQ`~>^<6D>K?cyP<)CP}Z``so^};kr>#z$<k4%<*_BT4*Yb*A7P6U!bx;8zpIkeRlQ(J2PVgnsP~%R|)0^3;{hHQ_w`hU10|_QO1|AD5NBm^)|(6eIHb`Y6FIv#C~u}RSQ#)ky5jWlkV<FEBLr3T41`&o3fzSY@xENZfWl+`<Tv#MSs)_&vrt<(nf$i5_7J;>A9q!$`=`LtmC1={qG16Us4n|obo}FnoT2H6!W_pXku}5K#{#v(bydC=TccLS8Y$DdU}Pk<6N$BO5dwQDsPSWTWTTTm42H#jp$~&Kh>X{YxR_^q;Ygo>EVA~T^R)d4Vh=0-2<Q|45va(q8UV=B{Tylv0(>$C*aZ?jjOo%%?weW?^w%B%yIIT01+%33=G^GP%{zZI3>h>Xr1vJ!;-(a*zYnVy~1{-U?t=R>>Fv$fw{_wHQzu2`hAM55YEDHW%1wFpFd4@gFiSDnOhBZ98>`P<^p7yA@4RILGW#Ug`Z4JK)UU;$td7#xT>2&n`LG?%j_Kt88|Z+e5{4Fr_gx*v0DuIjk(9z6zR;jwRv?b+jDC&;0$pu?b|BCAaYbT#Byz7P~D}KTLmc}0tHBr4uwIwgdG1W8n?<PIQ!8A;NiQMlQ)g;Nmgblb|H0w_YT0(1O_8}qtnH=C0q~HXc9`Zr!$H)M`w25Q_P^V0D!oy@$}HG6iZzv`Z7Tak!NU&X9QVx?xguyPKdGeGQDqsCH)_bFRXqMg@dC}HwlY2TAH>RmS<y1=i4qsE!`}_O#w|ees<K6@`!Ph0!#Wm(y#E#l3^m<Ub&-CudCO4ZZN#-f*S{SL%RcfZ_F8^SKq07+H|d2`d_w>1NOZ8(jHghHnbnx<5s0~Q{2*cIXL>qQF)YI9Q}Co=cDuEqwPOk--HaUavDk^pYB&)v*QBmKMjBexV~2nhgyd6894BS`?AQZYw6ZD=Lo2PNITT$n9sNUmloYMW>b^#efftF+osVY+37rFTp~1ZUKWDZ%3JnQe}qNl8>}?(>BthD3bjtq$KvhrpfKd4iE9@AfrV)=9W{>|!;TC89`})cVKy1v<o<v9AEDSKAAG+ZF5L!rWr_>l8UG7~W8yGFBw(Q^?iXIhX?VdC$@@Pdp)1YctB{_Zp&=Tt)74i*45EQdm~e()n0$z#9fuPGqJrTi3(o8Cjs5!yWJSxo#so89h}4%T9QLaIw)`Zk69yUO$jNWC6lJ!rS?NzXeNKQ2B3|D*H}G7Wy5#xHV>!YJHqjh(0V}u-p1v8~zxRkenU=iSmQ#%WH)iSoB<X^lLOmW?8n1!cl5n^>n?K*dSYHNxfiSb*0BZqy-xEYV`#(Wi!@89J4Wn4caR'}
def _load_release_module(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as exc:
        if exc.name != name:
            raise
    module = types.ModuleType(name)
    module.__file__ = '<embedded ' + name + '>'
    sys.modules[name] = module
    try:
        source = zlib.decompress(base64.b85decode(_EMBEDDED_MODULES[name]))
        exec(compile(source, module.__file__, 'exec'), module.__dict__)
    except Exception:
        sys.modules.pop(name, None)
        raise
    return module
workbench_extra = _load_release_module('workbench_extra')
extras_v2 = _load_release_module('extras_v2')

ROOT = Path(__file__).resolve().parent
DATA = Path.home() / '.local' / 'share' / 'pi-workbench'
DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
TOKEN_FILE = DATA / 'access-token'
SETTINGS_FILE = DATA / 'tasks.json'
PHOTOS = Path.home() / 'Pictures' / 'CCD Camera'
NAME_RE = re.compile(r'CCD_[0-9]{8}_[0-9]{6}_[0-9a-f]{6}\.jpg\Z')
LOCK = threading.Lock()
WAKE = threading.Event()
NETWORK_LOCK = threading.Lock()
NETWORK_SAMPLES = {}
MEMORY_CLEAN_LOCK = threading.Lock()
LAST_MEMORY_CLEAN = 0.0
DEFAULT = {
    'website': {'enabled': False, 'url': '', 'interval_seconds': 300, 'last_check': None,
                'result': None, 'changed_at': None, 'message': '', 'history': []},
    'photo': {'enabled': False, 'interval_seconds': 3600, 'last_run': None,
              'result': None, 'message': '', 'history': []},
}


def get_token():
    try:
        fd = os.open(TOKEN_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        value = TOKEN_FILE.read_text(encoding='ascii').strip()
        if not re.fullmatch(r'[A-Za-z0-9_-]{40,100}', value):
            raise RuntimeError('Access token file is invalid; check ' + str(TOKEN_FILE))
        return value
    value = secrets.token_urlsafe(32)
    with os.fdopen(fd, 'w', encoding='ascii') as stream:
        stream.write(value + '\n')
    return value


TOKEN = get_token()


def load_tasks():
    state = copy.deepcopy(DEFAULT)
    try:
        raw = json.loads(SETTINGS_FILE.read_text(encoding='utf-8'))
        for key in ('website', 'photo'):
            for field in state[key]:
                if field in raw.get(key, {}):
                    state[key][field] = raw[key][field]
            if not isinstance(state[key]['history'], list):
                state[key]['history'] = []
            state[key]['history'] = state[key]['history'][:10]
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return state


TASKS = load_tasks()


def save_tasks():
    # Caller holds LOCK. Atomic rename avoids corrupting config on interruption.
    temp = DATA / ('tasks.' + secrets.token_hex(6) + '.tmp')
    try:
        fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(TASKS, stream, ensure_ascii=False, indent=2)
        os.replace(temp, SETTINGS_FILE)
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass


def valid_url(value):
    if not isinstance(value, str) or len(value) > 2048:
        return False
    try:
        u = urlsplit(value)
        return (u.scheme in ('http', 'https') and bool(u.hostname) and
                not u.username and not u.password and u.port != 0 and
                not any(ord(c) < 32 for c in value))
    except ValueError:
        return False


def web_check(url):
    try:
        req = Request(url, headers={'User-Agent': 'PiWorkbench/1.0'}, method='GET')
        with urlopen(req, timeout=8) as response:
            return 'ok', 'HTTP ' + str(response.status)
    except HTTPError as exc:
        return 'error', 'HTTP ' + str(exc.code)
    except Exception as exc:
        return 'error', (str(getattr(exc, 'reason', exc)) or '连接失败')[:180]


def camera_shot():
    try:
        # A user may have started only the workbench since the last reboot.
        # Start the existing service only when an enabled photo task runs.
        check = subprocess.run(['systemctl', '--user', 'is-active', '--quiet', 'ccd-camera.service'],
                               capture_output=True, text=True, timeout=3)
        if check.returncode != 0:
            start = subprocess.run(['systemctl', '--user', 'start', 'ccd-camera.service'],
                                   capture_output=True, text=True, timeout=8)
            if start.returncode != 0:
                detail = (start.stderr or start.stdout).strip()
                return 'error', ('无法启动相机服务：' + (detail or '请检查服务配置'))[:180]
        deadline = time.monotonic() + 10
        last_error = '相机尚未就绪'
        while time.monotonic() < deadline:
            try:
                with urlopen('http://127.0.0.1:8091/api/status', timeout=2) as response:
                    state = json.loads(response.read(4096))
                if state.get('ready') is True:
                    break
                last_error = state.get('error') or last_error
            except (OSError, ValueError) as exc:
                last_error = str(getattr(exc, 'reason', exc))
            time.sleep(0.5)
        else:
            return 'error', ('相机启动后未就绪：' + str(last_error))[:180]
        req = Request('http://127.0.0.1:8091/api/capture', data=b'{"effect":"ccd"}',
                      headers={'Content-Type': 'application/json'}, method='POST')
        with urlopen(req, timeout=40) as response:
            result = json.loads(response.read(4096))
        if not result.get('url'):
            raise RuntimeError('相机未返回照片地址')
        return 'ok', '照片已保存'
    except HTTPError as exc:
        try:
            message = json.loads(exc.read(4096)).get('error', '')
        except Exception:
            message = ''
        return 'error', (message or '相机服务返回 HTTP ' + str(exc.code))[:180]
    except subprocess.TimeoutExpired:
        return 'error', '启动相机服务超时，请检查相机服务状态'
    except Exception as exc:
        return 'error', ('相机不可用：' + str(getattr(exc, 'reason', exc)))[:180]


def worker():
    while True:
        with LOCK:
            snapshot = copy.deepcopy(TASKS)
        now = time.time()
        site = snapshot['website']
        if site['enabled'] and valid_url(site['url']) and now - (site['last_check'] or 0) >= site['interval_seconds']:
            result, message = web_check(site['url'])
            checked = int(time.time())
            with LOCK:
                current = TASKS['website']
                if current['enabled'] and current['url'] == site['url']:
                    if current['result'] != result:
                        current['changed_at'] = checked
                        current['history'].insert(0, {'time': checked, 'result': result, 'message': message})
                        del current['history'][10:]
                    current.update(last_check=checked, result=result, message=message)
                    save_tasks()
        with LOCK:
            photo = copy.deepcopy(TASKS['photo'])
        now = time.time()
        if photo['enabled'] and now - (photo['last_run'] or 0) >= photo['interval_seconds']:
            result, message = camera_shot()
            finished = int(time.time())
            with LOCK:
                current = TASKS['photo']
                current.update(last_run=finished, result=result, message=message)
                current['history'].insert(0, {'time': finished, 'result': result, 'message': message})
                del current['history'][10:]
                save_tasks()
        WAKE.wait(5)
        WAKE.clear()


def network_details():
    """Read local interface addresses and observed traffic; never perform a speed test."""
    now = time.time()
    monotonic_now = time.monotonic()
    errors = []

    def ip_json(*args):
        try:
            result = subprocess.run(['ip', '-j', *args], capture_output=True,
                                    text=True, timeout=2, check=True)
            value = json.loads(result.stdout)
            if not isinstance(value, list):
                raise ValueError('invalid ip output')
            return value
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            errors.append(str(exc))
            return []

    addresses = ip_json('address', 'show')
    routes4 = ip_json('-4', 'route', 'show', 'default')
    routes6 = ip_json('-6', 'route', 'show', 'default')

    def gateways(routes):
        # Linux may report multiple defaults; prefer the lowest-metric route.
        selected = {}
        for route in sorted(routes, key=lambda item: item.get('metric', 0)):
            name = route.get('dev')
            if name and name not in selected:
                selected[name] = route.get('gateway')
        return selected

    gw4, gw6 = gateways(routes4), gateways(routes6)
    interfaces = []
    for info in addresses:
        name = info.get('ifname', '')
        if not name or name == 'lo' or '/' in name or name in ('.', '..'):
            continue
        base = Path('/sys/class/net') / name

        def number(path):
            try:
                value = int(path.read_text().strip())
                return value if value >= 0 else None
            except (OSError, ValueError):
                return None

        rx = number(base / 'statistics' / 'rx_bytes')
        tx = number(base / 'statistics' / 'tx_bytes')
        speed = number(base / 'speed')
        if speed == 0:
            speed = None
        rx_rate = tx_rate = None
        with NETWORK_LOCK:
            prior = NETWORK_SAMPLES.get(name)
            if prior:
                elapsed = monotonic_now - prior['time']
                # Reuse a recent rate when several clients request simultaneously.
                if elapsed < 0.8:
                    rx_rate, tx_rate = prior['rx_rate'], prior['tx_rate']
                else:
                    if rx is not None and prior['rx'] is not None and rx >= prior['rx']:
                        rx_rate = round((rx - prior['rx']) / elapsed, 1)
                    if tx is not None and prior['tx'] is not None and tx >= prior['tx']:
                        tx_rate = round((tx - prior['tx']) / elapsed, 1)
            if not prior or monotonic_now - prior['time'] >= 0.8:
                NETWORK_SAMPLES[name] = {'time': monotonic_now, 'rx': rx, 'tx': tx,
                                         'rx_rate': rx_rate, 'tx_rate': tx_rate}
        v4, v6 = [], []
        for address in info.get('addr_info', []):
            local = address.get('local')
            if not local:
                continue
            prefix = address.get('prefixlen')
            rendered = str(local) + ('/' + str(prefix) if prefix is not None else '')
            if address.get('family') == 'inet':
                v4.append(rendered)
            elif address.get('family') == 'inet6':
                v6.append(rendered)
        kind = 'wifi' if (base / 'wireless').exists() else (
            'ethernet' if number(base / 'type') == 1 else 'other')
        wifi_rx = wifi_tx = wifi_signal = None
        if kind == 'wifi':
            try:
                link = subprocess.run([shutil.which('iw') or '/usr/sbin/iw', 'dev', name, 'link'],
                                      capture_output=True, text=True, timeout=2, check=True).stdout

                def wifi_rate(direction):
                    match = re.search(r'^\s*' + direction + r' bitrate:\s*([\d.]+)\s*([KMG])Bit/s\b',
                                      link, re.MULTILINE | re.IGNORECASE)
                    if not match:
                        return None
                    multiplier = {'k': 0.001, 'm': 1.0, 'g': 1000.0}[match.group(2).lower()]
                    return round(float(match.group(1)) * multiplier, 3)

                wifi_rx, wifi_tx = wifi_rate('rx'), wifi_rate('tx')
                signal = re.search(r'^\s*signal:\s*(-?\d+(?:\.\d+)?)\s*dBm\b',
                                   link, re.MULTILINE | re.IGNORECASE)
                if signal:
                    wifi_signal = float(signal.group(1))
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
        interfaces.append({'name': name, 'state': info.get('operstate', 'UNKNOWN'),
                           'type': kind, 'mac': info.get('address'), 'mtu': info.get('mtu'),
                           'ipv4': v4, 'ipv6': v6, 'gateway4': gw4.get(name),
                           'gateway6': gw6.get(name), 'link_mbps': speed,
                           'wifi_rx_mbps': wifi_rx, 'wifi_tx_mbps': wifi_tx,
                           'wifi_signal_dbm': wifi_signal,
                           'rx_bytes': rx, 'tx_bytes': tx,
                           'rx_bytes_per_sec': rx_rate, 'tx_bytes_per_sec': tx_rate,
                           'is_default': name in gw4 or name in gw6})
    interfaces.sort(key=lambda item: (not item['is_default'], item['name']))
    return {'interfaces': interfaces, 'sampled_at': int(now),
            'error': '无法读取部分网络信息' if errors else None}


def status():
    memory = {}
    try:
        with open('/proc/meminfo', encoding='ascii') as f:
            for line in f:
                if line.startswith(('MemTotal:', 'MemAvailable:')):
                    k, v = line.split(':', 1)
                    memory[k] = int(v.strip().split()[0]) * 1024
    except (OSError, ValueError):
        pass
    try:
        uptime = float(Path('/proc/uptime').read_text().split()[0])
    except (OSError, ValueError, IndexError):
        uptime = None
    try:
        temp = round(int(Path('/sys/class/thermal/thermal_zone0/temp').read_text()) / 1000, 1)
    except (OSError, ValueError):
        temp = None
    try:
        p = subprocess.run(['systemctl', '--user', 'is-active', 'ccd-camera.service'],
                           capture_output=True, text=True, timeout=2)
        camera = p.stdout.strip()
        if camera not in ('active', 'inactive', 'failed', 'activating', 'deactivating'):
            camera = 'unknown'
    except (OSError, subprocess.TimeoutExpired):
        camera = 'unknown'
    try:
        p = subprocess.run(['hostname', '-I'], capture_output=True, text=True, timeout=2)
        # A failed address probe is unknown, not evidence of disconnection.
        addresses = p.stdout.split() if p.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        addresses = None
    try:
        disk = shutil.disk_usage(Path.home())
        disk_data = {'total_bytes': disk.total, 'free_bytes': disk.free}
    except OSError:
        disk_data = {'total_bytes': None, 'free_bytes': None}
    return {'hostname': socket.gethostname(), 'uptime_seconds': uptime, 'cpu_temp_c': temp,
            'memory': {'total_bytes': memory.get('MemTotal'), 'available_bytes': memory.get('MemAvailable')},
            'disk': disk_data, 'ip_addresses': addresses, 'camera_service': camera,
            'load_average': list(os.getloadavg()) if hasattr(os, 'getloadavg') else None,
            'reboot_required': Path('/var/run/reboot-required').exists()}


def diagnostics():
    processes = []
    try:
        p = subprocess.run(['ps', '-eo', 'pid=,pcpu=,pmem=,comm=', '--sort=-pcpu'],
                           capture_output=True, text=True, timeout=4, check=True)
        for line in p.stdout.splitlines()[:8]:
            fields = line.strip().split(None, 3)
            if len(fields) == 4:
                processes.append({'pid': int(fields[0]), 'cpu': float(fields[1]),
                                  'memory': float(fields[2]), 'name': fields[3]})
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    services = []
    for label, unit in [('工作台', 'pi-workbench.service'), ('CCD 相机', 'ccd-camera.service')]:
        try:
            p = subprocess.run(['systemctl', '--user', 'is-active', unit], capture_output=True, text=True, timeout=2)
            state = p.stdout.strip() or 'unknown'
        except (OSError, subprocess.SubprocessError):
            state = 'unknown'
        services.append({'name': label, 'state': state})
    return {'processes': processes, 'services': services}


# V3: diagnostics are read-only and deliberately omit private host identifiers.
V3_LOCK = threading.Lock()
V3_CPU_LAST = {}
V3_CPU_RESULT = {}
V3_CPU_TIME = 0.0
V3_PORTS = (('pilens', 8766), ('llamacpp', 8080), ('ollama', 11434), ('ccd', 8091))


def _v3_read(path):
    try:
        return Path(path).read_text(encoding='utf-8').strip()
    except (OSError, UnicodeError):
        return ''


def _v3_cpu_snapshot(raw):
    result = {}
    for line in raw.splitlines():
        fields = line.split()
        if len(fields) < 5 or not re.fullmatch(r'cpu(?:[0-9]+)?', fields[0]):
            continue
        try:
            # guest and guest_nice are already included in user/nice.
            ticks = [int(x) for x in fields[1:9]]
            result[fields[0]] = (sum(ticks), ticks[3] + (ticks[4] if len(ticks) > 4 else 0))
        except ValueError:
            continue
    return result


def _v3_cpu_delta(before, after):
    result = {}
    for name, (total, idle) in after.items():
        old = before.get(name)
        if old is None:
            result[name] = None
            continue
        elapsed, resting = total - old[0], idle - old[1]
        result[name] = round(100 * (elapsed - resting) / elapsed, 1) if elapsed > 0 and 0 <= resting <= elapsed else None
    return result


def _v3_cpu_usage():
    global V3_CPU_LAST, V3_CPU_RESULT, V3_CPU_TIME
    with V3_LOCK:
        now = time.monotonic()
        if now - V3_CPU_TIME >= 1 or not V3_CPU_LAST:
            current = _v3_cpu_snapshot(_v3_read('/proc/stat'))
            V3_CPU_RESULT = _v3_cpu_delta(V3_CPU_LAST, current)
            V3_CPU_LAST = current
            V3_CPU_TIME = now
        return dict(V3_CPU_RESULT)


def _v3_memory():
    result = {}
    for line in _v3_read('/proc/meminfo').splitlines():
        match = re.fullmatch(r'(MemTotal|MemAvailable|SwapTotal|SwapFree):\s+(\d+) kB', line)
        if match:
            result[match[1]] = int(match[2]) * 1024
    return result


def _v3_port_state(port):
    # Only fixed, local services; do not issue HTTP requests or start the camera.
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=.25):
            return 'listening'
    except ConnectionRefusedError:
        return 'not_listening'
    except OSError:
        return 'unknown'


def _v3_throttle():
    try:
        reply = subprocess.run(['vcgencmd', 'get_throttled'], capture_output=True,
                               text=True, timeout=1, check=True).stdout.strip()
        if not re.fullmatch(r'throttled=0x[0-9a-fA-F]+', reply):
            return None
        flags = int(reply.split('=')[1], 16)
        return {'value': hex(flags), 'undervoltage': bool(flags & 1),
                'frequency_capped': bool(flags & 2), 'throttled': bool(flags & 4),
                'soft_temperature_limit': bool(flags & 8),
                'historical': bool(flags & 0xf0000)}
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def _v3_gemma_state():
    try:
        result = subprocess.run(['systemctl', '--user', 'is-active', 'pilens-gemma.service'],
                                capture_output=True, text=True, timeout=1).stdout.strip()
        return result if result in ('active', 'inactive', 'failed', 'activating', 'deactivating') else 'unknown'
    except (OSError, subprocess.SubprocessError):
        return 'unknown'


def _v3_history_samples(history):
    # Older/corrupted history files may have a different shape or contain
    # non-numeric values. Only export finite numeric diagnostics; invalid
    # metrics become chart gaps and rows without a timestamp are unusable.
    raw = history.get('samples') if isinstance(history, dict) else None
    if not isinstance(raw, list):
        return []

    def numeric(value):
        if type(value) not in (int, float):
            return None
        try:
            return value if math.isfinite(value) else None
        except OverflowError:
            return None

    samples = []
    for item in raw[-1440:]:
        if not isinstance(item, dict):
            continue
        sample = {k: numeric(item.get(k))
                  for k in ('time', 'temperature', 'memory_percent', 'disk_free_bytes')}
        if sample['time'] is not None:
            samples.append(sample)
    return samples


def v3_overview():
    import platform
    memory = _v3_memory()
    usage = _v3_cpu_usage()
    release = {}
    try:
        release = platform.freedesktop_os_release()
    except (OSError, AttributeError):
        pass
    model = _v3_read('/proc/device-tree/model').strip('\x00') or None
    temp = _v3_read('/sys/class/thermal/thermal_zone0/temp')
    freq = _v3_read('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq')
    try:
        temperature = round(int(temp) / 1000, 1)
    except ValueError:
        temperature = None
    try:
        frequency = round(int(freq) / 1000)
    except ValueError:
        frequency = None
    try:
        disk = shutil.disk_usage(Path.home())
        storage = {'total_bytes': disk.total, 'free_bytes': disk.free}
        if hasattr(os, 'statvfs'):
            fs = os.statvfs(Path.home())
            storage.update(inodes_total=fs.f_files, inodes_free=fs.f_favail)
    except OSError:
        storage = {}
    samples = _v3_history_samples(extras_v2.get_history())
    return {'version': '3.0', 'timestamp': int(time.time()),
            'device': {'model': model, 'os': release.get('PRETTY_NAME'),
                       'architecture': platform.machine(), 'python': platform.python_version()},
            'cpu': {'percent': usage.get('cpu'),
                    'cores': [{'id': name, 'percent': value} for name, value in usage.items() if name != 'cpu'],
                    'frequency_mhz': frequency, 'temperature_c': temperature},
            'memory': {'total_bytes': memory.get('MemTotal'), 'available_bytes': memory.get('MemAvailable'),
                       'swap_total_bytes': memory.get('SwapTotal'), 'swap_free_bytes': memory.get('SwapFree')},
            'storage': storage, 'power': _v3_throttle(),
            'services': [{'id': name, 'port': port, 'state': _v3_port_state(port)} for name, port in V3_PORTS],
            'gemma_service': _v3_gemma_state(), 'history': samples}


LOGIN = r'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>个人工作台 · 登录</title><style>body{margin:0;font:16px/1.6 system-ui,sans-serif;background:#151a17;color:#eef2ea;display:grid;place-items:center;min-height:100vh}main{background:#202822;border:1px solid #364139;padding:32px;border-radius:16px;width:min(380px,calc(100vw - 64px));box-shadow:0 12px 40px #263e2c15}h1{font-size:24px}p{color:#a3b1a4}input{box-sizing:border-box;width:100%;padding:12px;border:1px solid #4c5d50;background:#151e18;color:#eef2ea;border-radius:8px;font:inherit}button{margin-top:15px;background:#b5d2b6;color:#19281e;border:0;border-radius:8px;padding:12px 20px;font:inherit;cursor:pointer}#language{float:right;background:#2e3b31;color:#eef2ea;margin:0;font-size:14px;padding:8px 12px}</style><main><button id="language" type="button" aria-label="Switch language">English</button><h1 id="heading">树莓派个人工作台</h1><p id="description">请输入工作台访问码。</p><form method="get" action="/"><input id="access" name="token" aria-label="访问码" placeholder="访问码" required autocomplete="off"><button id="submit" type="submit">进入工作台</button></form></main><script>(()=>{let lang='zh';try{lang=localStorage.getItem('pi-workbench-language')||'zh'}catch{}const paint=()=>{const en=lang==='en';document.documentElement.lang=en?'en':'zh-CN';document.title=en?'Pi Workbench · Sign in':'个人工作台 · 登录';document.getElementById('heading').textContent=en?'Raspberry Pi Workbench':'树莓派个人工作台';document.getElementById('description').textContent=en?'Enter your workbench access code.':'请输入工作台访问码。';const input=document.getElementById('access');input.placeholder=en?'Access code':'访问码';input.setAttribute('aria-label',input.placeholder);document.getElementById('submit').textContent=en?'Open workbench':'进入工作台';document.getElementById('language').textContent=en?'中文':'English'};document.getElementById('language').addEventListener('click',()=>{lang=lang==='en'?'zh':'en';try{localStorage.setItem('pi-workbench-language',lang)}catch{}paint()});paint()})();</script></html>'''.encode('utf-8')


class Handler(BaseHTTPRequestHandler):
    server_version = 'PiWorkbench/3.0'

    def log_message(self, fmt, *args):
        # Never log the access token in the query string.
        pass

    def send_data(self, code, data, kind, headers=()):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, code, value):
        self.send_data(code, json.dumps(value, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def authorized(self):
        try:
            cookies = SimpleCookie(self.headers.get('Cookie', ''))
            token = cookies.get('pi_workbench')
            return token is not None and hmac.compare_digest(token.value, TOKEN)
        except Exception:
            return False

    def do_GET(self):
        # The service is accessed on the Pi or via an SSH tunnel. Reject other
        # Host names as protection against DNS rebinding to loopback.
        if urlsplit('http://' + self.headers.get('Host', '')).hostname not in ('localhost', '127.0.0.1'):
            self.send_json(403, {'error': '请通过本机或 SSH 隧道访问'})
            return
        parsed = urlsplit(self.path)
        if parsed.path == '/':
            supplied = parse_qs(parsed.query).get('token', [''])[0]
            if re.fullmatch(r'[A-Za-z0-9_-]{40,100}', supplied) and hmac.compare_digest(supplied, TOKEN):
                self.send_data(303, b'', 'text/plain', [('Location', '/'),
                    ('Set-Cookie', 'pi_workbench=' + TOKEN + '; HttpOnly; SameSite=Strict; Path=/')])
                return
            if not self.authorized():
                self.send_data(200, LOGIN, 'text/html; charset=utf-8')
                return
            try:
                self.send_data(200, (ROOT / 'index.html').read_bytes(), 'text/html; charset=utf-8')
            except OSError:
                self.send_json(500, {'error': '工作台页面无法读取'})
            return
        if not self.authorized():
            self.send_json(401, {'error': '请先登录工作台'})
            return
        if parsed.path == '/api/status':
            self.send_json(200, status())
        elif parsed.path == '/api/v3/overview':
            self.send_json(200, v3_overview())
        elif parsed.path == '/api/files':
            try:
                q = parse_qs(parsed.query)
                self.send_json(200, workbench_extra.listing(q.get('root', ['files'])[0], q.get('path', [''])[0]))
            except (ValueError, OSError) as exc:
                self.send_json(400, {'error': str(exc)})
        elif parsed.path == '/api/files/download':
            try:
                q = parse_qs(parsed.query)
                p = workbench_extra.resolve(q.get('root', ['files'])[0], q.get('path', [''])[0])
                if not p.is_file():
                    raise ValueError('文件不存在')
                with p.open('rb') as f:
                    size = os.fstat(f.fileno()).st_size
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/octet-stream')
                    self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(p.name))
                    self.send_header('Content-Length', str(size))
                    self.send_header('X-Content-Type-Options', 'nosniff')
                    self.end_headers()
                    try:
                        shutil.copyfileobj(f, self.wfile, 65536)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
            except (ValueError, OSError) as exc:
                self.send_json(400, {'error': str(exc)})
        elif parsed.path in ('/api/storage', '/api/services', '/api/v2/history', '/api/v2/backup', '/api/v2/network', '/api/v2/shortcuts'):
            try:
                fn = {'/api/storage': workbench_extra.storage, '/api/services': workbench_extra.services,
                      '/api/v2/history': extras_v2.get_history, '/api/v2/backup': extras_v2.get_backup,
                      '/api/v2/network': extras_v2.network_check, '/api/v2/shortcuts': extras_v2.get_shortcuts}[parsed.path]
                self.send_json(200, fn())
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                self.send_json(400, {'error': str(exc)})
        elif parsed.path == '/api/network':
            self.send_json(200, network_details())
        elif parsed.path == '/api/diagnostics':
            self.send_json(200, diagnostics())
        elif parsed.path == '/api/fan':
            self.send_json(200, fan_control.read_fan())
        elif parsed.path == '/api/update':
            self.send_json(200, update_service.get_update_status())
        elif parsed.path == '/api/tasks':
            with LOCK:
                data = copy.deepcopy(TASKS)
            self.send_json(200, data)
        elif parsed.path == '/api/photos':
            names = sorted((p.name for p in PHOTOS.glob('CCD_*.jpg') if NAME_RE.fullmatch(p.name)), reverse=True)[:12]
            self.send_json(200, {'photos': [{'name': name, 'url': '/photo/' + quote(name)} for name in names]})
        elif parsed.path.startswith('/photo/'):
            name = unquote(parsed.path[len('/photo/'):])
            if not NAME_RE.fullmatch(name):
                self.send_json(404, {'error': '未找到照片'})
                return
            try:
                self.send_data(200, (PHOTOS / name).read_bytes(), 'image/jpeg')
            except OSError:
                self.send_json(404, {'error': '未找到照片'})
        else:
            self.send_json(404, {'error': '页面不存在'})

    def do_POST(self):
        global LAST_MEMORY_CLEAN
        if urlsplit('http://' + self.headers.get('Host', '')).hostname not in ('localhost', '127.0.0.1'):
            self.send_json(403, {'error': '请通过本机或 SSH 隧道访问'})
            return
        if not self.authorized():
            self.send_json(401, {'error': '请先登录工作台'})
            return
        path = urlsplit(self.path).path
        if path not in ('/api/tasks', '/api/fan', '/api/update', '/api/camera/service', '/api/camera/capture', '/api/memory/clear', '/api/files/action', '/api/services/action', '/api/power', '/api/v2/backup/config', '/api/v2/backup/run', '/api/v2/shortcuts', '/api/v2/speed'):
            self.send_json(404, {'error': '页面不存在'})
            return
        origin = self.headers.get('Origin', '')
        parsed = urlsplit(origin)
        if parsed.scheme not in ('http', 'https') or parsed.netloc != self.headers.get('Host'):
            self.send_json(403, {'error': '请求来源不受信任'})
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= (7 * 1024 * 1024 if path == '/api/files/action' else 8192):
                raise ValueError('请求数据大小不正确')
            data = json.loads(self.rfile.read(length))
            if path != '/api/v2/shortcuts' and not isinstance(data, dict):
                raise ValueError('请求格式不正确')
            if path in ('/api/files/action', '/api/services/action', '/api/power', '/api/v2/backup/config', '/api/v2/backup/run', '/api/v2/shortcuts', '/api/v2/speed'):
                if path == '/api/files/action': result = workbench_extra.action(data)
                elif path == '/api/services/action': result = workbench_extra.service_action(data)
                elif path == '/api/power': result = workbench_extra.power(data, update_service.get_update_status())
                elif path == '/api/v2/backup/config': result = extras_v2.configure_backup(data)
                elif path == '/api/v2/backup/run': result = extras_v2.run_backup()
                elif path == '/api/v2/shortcuts': result = extras_v2.save_shortcuts(data)
                else: result = extras_v2.speed_test()
                self.send_json(200, result)
                return
            if path == '/api/memory/clear':
                if not MEMORY_CLEAN_LOCK.acquire(blocking=False):
                    raise ValueError('清理正在进行中')
                try:
                    if time.monotonic() - LAST_MEMORY_CLEAN < 30:
                        raise ValueError('请等待 30 秒后再次清理')
                    before = status()['memory']['available_bytes']
                    result = subprocess.run(['sudo', '-n', '/usr/local/libexec/pi-workbench-memory'], capture_output=True, text=True, timeout=30)
                    if result.returncode:
                        raise RuntimeError('无法释放系统缓存，请检查清理助手权限')
                    LAST_MEMORY_CLEAN = time.monotonic()
                    after = status()['memory']['available_bytes']
                    self.send_json(200, {'ok': True, 'before': before, 'after': after})
                finally:
                    MEMORY_CLEAN_LOCK.release()
                return
            if path == '/api/camera/capture':
                result, message = camera_shot()
                self.send_json(200 if result == 'ok' else 500, {'ok': result == 'ok', 'error': '' if result == 'ok' else message})
                return
            if path == '/api/camera/service':
                action = data.get('action')
                if action not in ('start', 'restart', 'stop'):
                    raise ValueError('不支持的相机操作')
                if action != 'start':
                    workbench_extra.check_camera()
                process = subprocess.run(['systemctl', '--user', action, 'ccd-camera.service'], capture_output=True, text=True, timeout=12)
                if process.returncode:
                    raise RuntimeError((process.stderr or process.stdout or '相机服务操作失败')[:250])
                self.send_json(200, {'ok': True, 'camera_service': action})
                return
            if path == '/api/fan':
                self.send_json(200, fan_control.set_fan(data))
                return
            if path == '/api/update':
                self.send_json(200, update_service.start_update(data['target'], data['action']))
                return
            web = data['website']
            photo = data['photo']
            if not isinstance(web['enabled'], bool) or not isinstance(photo['enabled'], bool):
                raise ValueError('任务开关格式不正确')
            url = web['url'].strip()
            if url and not valid_url(url):
                raise ValueError('请输入有效的 HTTP 或 HTTPS 网站地址')
            if web['enabled'] and not valid_url(url):
                raise ValueError('请填写要检查的网站地址')
            wi, pi = int(web['interval_seconds']), int(photo['interval_seconds'])
            if not 60 <= wi <= 604800:
                raise ValueError('网站检查间隔须在 60 秒至 7 天之间')
            if not 300 <= pi <= 604800:
                raise ValueError('拍照间隔须在 300 秒至 7 天之间')
            with LOCK:
                if TASKS['website']['url'] != url:
                    TASKS['website'].update(last_check=None, result=None, changed_at=None, message='', history=[])
                TASKS['website'].update(enabled=web['enabled'], url=url, interval_seconds=wi)
                TASKS['photo'].update(enabled=photo['enabled'], interval_seconds=pi)
                save_tasks()
                result = copy.deepcopy(TASKS)
            WAKE.set()
            self.send_json(200, result)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self.send_json(400, {'error': str(exc) or '任务设置格式不正确'})
        except RuntimeError as exc:
            self.send_json(500, {'error': str(exc) or '操作失败'})
        except subprocess.TimeoutExpired:
            self.send_json(500, {'error': '操作超时，请检查服务状态'})
        except OSError:
            self.send_json(500, {'error': '无法保存任务设置'})


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == '__main__':
    workbench_extra.ROOTS['files'].mkdir(exist_ok=True)
    extras_v2.start(status)
    server = Server(('127.0.0.1', 8092), Handler)
    fan_control.start_fan_controller()
    threading.Thread(target=worker, daemon=True).start()
    print('Pi Workbench listening on 127.0.0.1:8092 (use SSH tunneling for remote access)', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
