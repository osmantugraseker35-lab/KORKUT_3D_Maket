"""KORKUT silah sistemi araci (SSA), ACV-30 paletli govde - 1:50 basilabilir maket.
Boy 7.07 m ve govde tavani 2.2 m ikincil kaynaktan, kalan oranlar fotograflardan.
Koordinatlar mm. X: arkadan buruna, Y: sol (+Y), Z: yukari, z=0 yer.
"""
import math, os, sys
import numpy as np
from manifold3d import Manifold, CrossSection
from ortak import *

HW = 35.4                 # ust govde yari genisligi
ZU, ROOF = 22.0, 44.0     # ust govde tabani (sponson alti) ve tavan
TW = 23.6                 # alt tekne yari genisligi
WIN, WOUT = TW + 0.13, 33.2
TEKER, TR, TZ, BANT = [34.5 + 15.7 * i for i in range(6)], 6.8, 8.6, 1.8
AVARA, AZ, AR = 19.5, 12.4, 5.2
CER, CZ, CR = 129.6, 13.2, 6.0
KULE_X, BILEZIK, KULE_Z, KULE_T = 62.0, 2.5, ROOF + 2.5, 66.0
J = []


def daire(u, v, r, n=64):
    return CrossSection.circle(r, n).translate([u, v])


def cyly(x, z, y0, y1, r, r1=None, seg=48):
    """y0'dan y1'e; r y0 ucunda."""
    m = Manifold.cylinder(abs(y1 - y0), r, r if r1 is None else r1, seg)
    return m.rotate([-90 if y1 > y0 else 90, 0, 0]).translate([x, y0, z])


def kesik(x0, x1, y0, y1, z0, z1, ch):
    """Ust kenarlari pahli kutu."""
    return hull(box(x0, x1, y0, y1, z0, z1 - ch), box(x0 + ch, x1 - ch, min(y0, y1) + ch, max(y0, y1) - ch, z1 - ch, z1))


def ayna(m, s):
    return m if s > 0 else m.mirror([0, 1, 0])


# ------------------------------------------------------------ PALETLER (+Y kurulur)
def palet():
    disk = [daire(x, TZ, TR) for x in TEKER] + [daire(AVARA, AZ, AR), daire(CER, CZ, CR)]
    dis = CrossSection.batch_hull([d.offset(BANT, JoinType.Round, 2.0, 64) for d in disk])
    ic = dis.offset(-BANT, JoinType.Round, 2.0, 64)
    nok = np.array(max(dis.to_polygons(), key=len))
    seg = np.roll(nok, -1, axis=0) - nok
    uz = np.linalg.norm(seg, axis=1)
    top = np.concatenate([[0], np.cumsum(uz)])

    def yer(s):
        s %= top[-1]
        i = min(int(np.searchsorted(top, s, "right")) - 1, len(nok) - 1)
        t = seg[i] / uz[i]
        return nok[i] + t * (s - top[i]), np.degrees(np.arctan2(t[1], t[0]))

    n = int(top[-1] // 3.2)
    adim = top[-1] / n
    ara, pim, pabuc = CrossSection(), CrossSection(), []
    ym = (WIN + WOUT) / 2
    for k in range(n):
        p, a = yer(k * adim)
        ara += CrossSection.square([0.75, 1.5], True).rotate(a).translate(p.tolist())     # bakla arasi
        ar = np.radians(a)
        ic_n = np.array([-np.sin(ar), np.cos(ar)])
        pim += daire(*(p + ic_n * 1.15).tolist(), 0.42, 12)                               # bakla pimi
        q, b = yer((k + 0.5) * adim)
        oluk = CrossSection.square([1.3, 1.1], True).rotate(b).translate(q.tolist())      # pabuc ortasi
        pabuc.append(c_xz(oluk, ym - 1.3, ym + 1.3))
    bant = c_xz(dis - ic - ara, WIN, WOUT) - union(pabuc) - c_xz(pim, WOUT - 0.45, WOUT + 1)

    teker, lastik = [], []
    for x in TEKER:
        t = c_xz(daire(x, TZ, TR), WIN, WOUT)
        oyma = (daire(x, TZ, 5.0) - daire(x, TZ, 3.5)) + (daire(x, TZ, 1.9) - daire(x, TZ, 1.4))
        for k in range(8):
            a = 2 * np.pi * (k + 0.5) / 8
            oyma += daire(x + 2.65 * np.cos(a), TZ + 2.65 * np.sin(a), 0.4, 12)
        t -= c_xz(oyma, WOUT - 0.8, WOUT + 1)
        t += cyly(x, TZ, WOUT - 0.8, WOUT, 0.6, seg=16)
        teker.append(t)
        lastik.append(t ^ c_xz(daire(x, TZ, TR + 0.1) - daire(x, TZ, 5.0), WIN + 3.0, WOUT))
    # cer dislisi
    d = daire(CER, CZ, CR)
    for k in range(13):
        a = 2 * np.pi * k / 13
        d -= daire(CER + CR * np.cos(a), CZ + CR * np.sin(a), 0.75, 12)
    t = c_xz(d, WIN, WOUT)
    oyma = daire(CER, CZ, 4.0) - daire(CER, CZ, 2.6)
    for k in range(6):
        a = 2 * np.pi * k / 6
        oyma += daire(CER + 1.6 * np.cos(a), CZ + 1.6 * np.sin(a), 0.4, 12)
    teker.append(t - c_xz(oyma, WOUT - 0.8, WOUT + 1))
    # avara
    t = c_xz(daire(AVARA, AZ, AR), WIN, WOUT)
    oyma = daire(AVARA, AZ, 1.4) - daire(AVARA, AZ, 0.9)
    for k in range(6):
        a = 2 * np.pi * (k + 0.5) / 6
        oyma += daire(AVARA + 3.0 * np.cos(a), AZ + 3.0 * np.sin(a), 0.9, 20)
    teker.append(t - c_xz(oyma, WOUT - 0.8, WOUT + 1))
    for x in (55.0, 92.0):                                                               # donus makaralari
        teker.append(c_xz(daire(x, 17.0, 1.9), WIN, WOUT))
    teker, lastik = union(teker), union(lastik)
    ag = c_xz(ic.offset(0.05), WIN, WIN + 3.5)
    arka = ag - teker - bant
    aralik = union(c_xz(daire(x, TZ, TR + 0.5) - daire(x, TZ, TR), WOUT - 0.8, WOUT + 1) for x in TEKER)
    bant -= aralik
    teker -= bant
    return bant, teker, lastik, arka


bant, teker, lastik, ag = palet()
birim, birim_renk = {}, {}
D_PAL, K_PAL = d_sect(2.0, 1.4), r_sect(5.0, 3.4)
for ad, s in (("palet_sol", 1), ("palet_sag", -1)):
    g = [yan_gecme(f"{ad}: arka D pim", ad, "alt_govde", D_PAL, 50.2, 12.0, TW, s, bosluk=0.13),
         yan_gecme(f"{ad}: on dikdortgen pim", ad, "alt_govde", K_PAL, 97.3, 12.0, TW, s, bosluk=0.13)]
    J += g
    pim = union(j.pin for j in g)
    govde_ = ayna(bant + teker + ag, s)
    birim[ad] = govde_ + pim
    koyu = ayna(ag, s) + pim
    las = ayna(lastik, s)
    tk = ayna(teker, s) - las
    birim_renk[ad] = {"lastik": las, "koyu": koyu - ayna(teker, s), "jant": tk,
                      "palet": ayna(bant, s) - ayna(teker, s) - koyu}

# ------------------------------------------------------------ ALT TEKNE
alt = xz([[7.0, ZU], [7.0, 12.0], [13.0, 6.0], [128.0, 6.0], [139.0, ZU]], -TW, TW)
alt_ek, alt_oyuk = [], []


def on_x(z):
    """Alt on sacin z yuksekligindeki x'i."""
    return 128.0 + (z - 6.0) * 11.0 / (ZU - 6.0)


def on_sac(y, z, d0, d1, sec):
    """On sac yuzeyine dik ekstrude kesit (u: y, v: sac boyunca yukari)."""
    a, b = 11.0, ZU - 6.0
    n = float(np.hypot(a, b))
    m = sec.extrude(d1 - d0).translate([0, 0, d0])
    return m.transform([[0, a / n, b / n, on_x(z)], [1, 0, 0, y], [0, b / n, -a / n, z]])


for s in (1, -1):
    y = s * 17.5                                                        # nihai tahrik kapagi, alti damla
    alt_ek.append(hull(on_sac(y, 13.0, -0.4, 0.2, daire(0, 0, 4.6)), on_sac(y, 13.0, 1.8, 2.0, daire(0, 0, 3.4)),
                       on_sac(y, 13.0, -0.4, 0.0, rect(-0.5, -7.4, 0.5, -6.0))))
    for y2 in (s * 10.0, s * 4.0):                                      # ceki kulaklari
        k = hull(on_sac(y2, 18.0, -0.4, 1.8, rect(-1.0, -1.0, 1.0, 1.6)), on_sac(y2, 18.0, -0.4, 0.0, rect(-1.0, -3.4, 1.0, -1.0)))
        alt_ek.append(k - on_sac(y2, 18.0, -1.0, 3.0, daire(0, 0, 0.5, 16)))
for y in np.arange(-9.0, 10.0, 4.5):
    for z in (9.0, 20.5):
        alt_oyuk.append(on_sac(y, z, -0.4, 1.0, daire(0, 0, 0.55, 12)))
for y in (-12.0, 12.0):                                                 # alt on sac ek cizgileri
    alt_oyuk.append(on_sac(y, 14.5, -0.35, 1.0, rect(-0.25, -7.0, 0.25, 7.0)))
# arka yuz: rampa alt yarisi ve menteseler
rampa = rect(-12.0, 8.5, 12.0, 41.0)
ram_oluk = c_yz(rampa - rampa.offset(-0.6, JT), 6.0, 7.4)
alt_oyuk.append(ram_oluk)
for y in (-8.0, 8.0):
    alt_ek.append(hull(box(6.0, 7.2, y - 2.0, y + 2.0, 14.0, 15.6), box(7.0, 7.3, y - 2.0, y + 2.0, 12.4, 14.0)))
# teker suspansiyon gobekleri (tekerlerin arasindan gorunur)
for s in (1, -1):
    for x in TEKER:
        alt_ek.append(box(x - 9.0, x - 6.5, *sorted((s * (TW - 0.2), s * (TW + 0.13))), 6.0, 8.0))
alt += union(alt_ek)
alt -= union(alt_oyuk)

# ------------------------------------------------------------ UST GOVDE
XT, XN, ZN = 114.0, 139.0, 27.0          # egik sacin basi ve ucu


def zg(x):
    return ROOF - max(0.0, x - XT) * (ROOF - ZN) / (XN - XT)


def egik(c, d0, d1):
    """Egik on sac yuzeyi: u = y, v = uctan yukari/geri, d = disa dogru."""
    a, b = XN - XT, ROOF - ZN
    n = float(np.hypot(a, b))
    return c.extrude(d1 - d0).translate([0, 0, d0]).transform([[0, -a / n, b / n, XN], [1, 0, 0, 0], [0, b / n, a / n, ZN]])


EGIK_L = float(np.hypot(XN - XT, ROOF - ZN))
ust = xz([[7.0, ZU], [XN, ZU], [XN, ZN], [XT, ROOF], [7.0, ROOF]], -HW, HW)
ust = ust ^ xy([[0, -HW], [130.0, -HW], [XN, -HW + 3.0], [XN, HW - 3.0], [130.0, HW], [0, HW]], 0, 99)
ek, oyuk, sonra, koyu, cam, krem, kirmizi = [], [], [], [], [], [], []
oluk_u, civ_u = [], []                  # boyama: oluk dibi ve civata basi

# camurluklar motor kapagindan 1 mm asagida
for u0, u1 in ((23.6, 40.0), (-40.0, -23.6)):
    ust -= egik(rect(u0, 4.0, u1, EGIK_L + 2.0), -1.0, 3.0)
# motor kapagi: kabarik plaka, hava agzi, izgara, civatalar
kapak = CrossSection.square([43.0, EGIK_L - 2.0], True).offset(-2.0, JT).offset(2.0, JoinType.Round, 2.0, 32).translate([0, EGIK_L / 2])
ek.append(hull(egik(kapak, -0.2, 0.4), egik(kapak.offset(-1.4, JT), 1.5, 1.6)))
oyuk.append(egik(CrossSection.square([40.0, 0.5], True).translate([0, EGIK_L * 0.62]), 1.15, 3))
agiz = cs([(-10.0, 11.0), (-4.0, 11.0), (-4.8, 16.0), (-9.2, 16.0)])
oyuk.append(egik(agiz, -0.2, 3))
koyu.append(egik(agiz, -0.6, -0.1))
for v in np.arange(21.0, 27.0, 1.6):
    oyuk.append(egik(rect(5.0, v, 17.0, v + 0.7), 0.8, 3))
    koyu.append(egik(rect(5.0, v, 17.0, v + 0.7), 0.4, 0.85))
for y in (-19.5, -6.5, 6.5, 19.5):
    for v in (6.0, 17.4, 27.0):
        ek.append(egik(daire(y, v, 0.6, 12), 1.4, 2.0))
        civ_u.append(egik(daire(y, v, 0.62, 12), 1.5, 2.1))
# on kenardaki uc siyah lastik serit
for y0, y1 in ((-19.0, -12.5), (-10.5, 10.5), (12.5, 19.0)):
    ust_on = egik(cs([(y0, 1.4), (y1, 1.4), (y1, 1.5), (y0, 1.5)]), 0.6, 1.0)
    ek.append(hull(ust_on, egik(cs([(y0, 2.6), (y1, 2.6), (y1 - 0.9, 3.8), (y0 + 0.9, 3.8)]), 0.6, 2.1)))
    koyu.append(egik(rect(y0, 1.4, y1, 3.8), 1.4, 2.2))
# kapak on alti: mentese sirasi ve civatalar
oyuk.append(box(XN - 0.4, XN + 2, -34.0, 34.0, 25.2, 25.7))
oluk_u.append(box(XN - 0.5, XN - 0.4, -34.0, 34.0, 25.2, 25.7))
for y in (-20.0, -12.0, 12.0, 20.0):
    ek.append(box(XN - 0.1, XN + 0.6, y - 1.6, y + 1.6, 23.2, 24.8))
for y in (-32.0, -27.0, -3.0, 3.0, 27.0, 32.0):
    ek.append(cylx(XN - 0.1, XN + 0.5, y, 23.9, 0.65, 16))
    civ_u.append(cylx(XN, XN + 0.6, y, 23.9, 0.7, 16))

# camurluk ustu: far kutulari, aynalar
for s in (1, -1):
    y = s * 30.0
    far = kesik(116.0, 122.5, y - 3.3, y + 3.3, zg(122.5) - 2.0, ROOF + 4.6, 0.9)
    far += hull(box(117.0, 121.0, y - 2.0, y + 2.0, ROOF - 1, ROOF + 2.0), box(116.5, 124.0, y - 2.4, y + 2.4, zg(124.0) - 1.6, zg(124.0) - 0.8))
    yuz = box(122.0, 123.5, y - 2.4, y + 2.4, ROOF + 0.4, ROOF + 3.6)
    far -= yuz
    ek.append(far)
    for z in (ROOF + 0.8, ROOF + 1.9, ROOF + 3.0):                       # koruma izgarasi
        sonra.append(box(121.9, 122.5, y - 2.5, y + 2.5, z - 0.25, z + 0.25))
    krem.append(box(121.6, 122.1, y - 2.0, y + 2.0, ROOF + 0.8, ROOF + 3.2))
    sonra.append(box(121.6, 122.1, y - 2.0, y + 2.0, ROOF + 0.8, ROOF + 3.2))
    # ikinci far: camurlugun on kosesinde yuvarlak
    xf, zf = 133.0, zg(133.0)
    ek.append(hull(box(xf - 2.5, xf, s * 27.0, s * 32.0, zf - 2.0, zf - 0.6), cylx(xf, xf + 1.6, s * 29.5, zf + 0.2, 1.9, 24)))
    oyuk.append(cylx(xf + 1.1, xf + 3, s * 29.5, zf + 0.2, 1.2, 24))
    krem.append(cylx(xf + 0.7, xf + 1.15, s * 29.5, zf + 0.2, 1.2, 24))
    # ayna
    ym = s * 34.0
    ayna_ = cylz(113.0, ym, ROOF - 0.5, ROOF + 6.0, 0.65, seg=16)
    ayna_ += hull(box(112.4, 113.6, ym - 0.6, ym + 0.6, ROOF + 4.4, ROOF + 4.6), box(112.2, 113.8, ym - s * 2.0, ym + s * 1.4, ROOF + 6.0, ROOF + 6.2),
                  box(112.2, 113.8, ym - s * 2.0, ym + s * 1.4, ROOF + 10.5, ROOF + 10.7))
    ek.append(ayna_)
    koyu.append(ayna_ ^ box(100, 120, -40, 40, ROOF + 4.4, ROOF + 11))

# tavan: kule bilezigi, kapaklar, periskoplar
ek.append(cylz(KULE_X, 0, ROOF - 0.05, ROOF + BILEZIK, 19.5, seg=96))
for k in range(28):
    a = 2 * np.pi * k / 28
    oyuk.append(cylz(KULE_X + 19.5 * np.cos(a), 19.5 * np.sin(a), ROOF + 0.6, ROOF + 1.8, 0.55, seg=12))


def kapak_yuv(x, y, r):
    k = cylz(x, y, ROOF - 0.05, ROOF + 1.3, r, r - 0.3)
    k -= cylz(x, y, ROOF + 0.8, ROOF + 3, r - 0.9) - cylz(x, y, ROOF, ROOF + 4, r - 1.5)
    k += box(x - r - 0.5, x - r + 1.0, y - 1.3, y + 1.3, ROOF - 0.05, ROOF + 1.6)
    k += box(x - 0.5, x + 0.5, y - 1.5, y + 1.5, ROOF + 1.2, ROOF + 1.9)
    return k


def periskop(x, y, aci):
    """Egik yuzlu gozlem blogu; cam yuzu 'aci' yonune bakar."""
    g = hull(box(-1.1, 1.1, -1.5, 1.5, -0.05, 0.6), box(-1.1, 0.4, -1.5, 1.5, 1.7, 1.8))
    c = hull(box(0.6, 1.3, -1.0, 1.0, 0.55, 0.65), box(0.0, 1.3, -1.0, 1.0, 1.4, 1.5))
    yer_ = lambda m: m.rotate([0, 0, aci]).translate([x, y, ROOF])
    ek.append(yer_(g))
    cam.append(yer_(c ^ g))


ek.append(kapak_yuv(100.0, 27.0, 5.2))                                   # surucu (sol on)
for dx, dy, a in ((6.6, 0, 0), (5.0, 4.6, 40), (5.0, -4.6, -40)):
    periskop(100.0 + dx, 27.0 + dy, a)
ek.append(kapak_yuv(96.0, -27.0, 5.0))                                   # sag on kapak
for dx, dy, a in ((6.4, 0, 0), (3.2, -5.6, -60), (-2.0, -6.2, -100), (4.8, 4.3, 42)):
    periskop(96.0 + dx, -27.0 + dy, a)
ek.append(kapak_yuv(27.0, 20.0, 5.6))
ek.append(kapak_yuv(27.0, -20.0, 5.6))
kare = kesik(11.0, 22.0, -9.0, 9.0, ROOF - 0.05, ROOF + 1.2, 0.5)
ek.append(kare - (box(11.8, 21.2, -8.2, 8.2, ROOF + 0.85, ROOF + 2) - box(12.4, 20.6, -7.6, 7.6, ROOF, ROOF + 3)))
for x, y in ((10.0, 32.5), (10.0, -32.5), (42.0, 32.5), (42.0, -32.5), (84.0, 32.5), (84.0, -32.5), (111.0, 20.0), (111.0, -20.0)):
    halka = c_xz(daire(x, ROOF + 0.9, 1.6, 24) - daire(x, ROOF + 0.9, 0.7, 16), y - 0.5, y + 0.5)
    ek.append(halka ^ box(x - 3, x + 3, y - 1, y + 1, ROOF - 0.05, ROOF + 4))
for x in (36.0, 39.0, 85.0, 88.0):                                       # yakit/servis kapaklari
    for y in (-27.0, 27.0):
        ek.append(cylz(x, y, ROOF - 0.05, ROOF + 0.45, 0.9, seg=16))
for y in (-24.0, 24.0):                                                  # tavan kenari sac eki
    for x0, x1 in ((34.0, 40.0), (84.0, 92.0)):
        oyuk.append(box(x0, x1, y - 0.25, y + 0.25, ROOF - 0.35, ROOF + 1))

# yan duvar (etek altinda kalmayan on kose) ve arka yuz
for s in (1, -1):
    for x in np.arange(12.0, 130.0, 12.0):
        ek.append(box(x - 1.0, x + 1.0, *sorted((s * (HW - 0.2), s * HW)), ZU, ZU + 1.5))

ust += union(ek)
ust -= union(oyuk)

# arka: rampa ust yarisi, kapi, iki sandik, hidrojet agizlari
oyuk = [ram_oluk]
kapi = rect(-5.5, 23.5, 5.5, 37.0)
oyuk.append(c_yz(kapi - kapi.offset(-0.55, JT), 6.0, 7.4))
oluk_u.append(c_yz(kapi - kapi.offset(-0.55, JT), 7.4, 7.5) + c_yz(rampa - rampa.offset(-0.6, JT), 7.4, 7.5))
ek = [box(6.3, 7.1, 1.6, 3.6, 29.0, 31.5), box(6.3, 7.1, -3.6, -2.6, 30.0, 34.0)]
for y in (-7.0, 7.0):
    ek.append(box(6.2, 7.1, y - 1.6, y + 1.6, 41.6, 43.2))
ust += union(ek)
ust -= union(oyuk)
for s in (1, -1):
    y0, y1 = sorted((s * 13.0, s * 34.5))
    sandik = hull(box(0.0, 7.1, y0, y1, 27.0, 44.6), box(5.0, 7.1, y0, y1, 22.0, 22.1))   # alti 45 derece
    kap = rect(y0 + 2.0, 29.0, y1 - 2.0, 42.5)
    sandik -= c_yz(kap - kap.offset(-0.55, JT), -1, 0.45)
    ym = (y0 + y1) / 2
    sandik -= box(-1, 0.6, ym - 1.0, ym + 1.0, 33.0, 36.5) - box(-1, 2, ym - 0.45, ym + 0.45, 33.5, 36.0)
    for y in (y0 + 3.5, y1 - 3.5):
        sandik += box(-0.4, 0.1, y - 1.6, y + 1.6, 40.8, 41.9)
    ust += sandik
    # stop lambasi kutusu
    l0, l1 = sorted((s * 29.5, s * 34.0))
    lk = box(0.6, 6.5, l0, l1, 44.5, 50.0) - box(-1, 1.3, l0 + 0.7, l1 - 0.7, 45.2, 49.3)
    ust += lk
    lens = cylx(0.9, 1.35, (l0 + l1) / 2, 47.2, 1.5, 24)
    ust += lens
    kirmizi.append(lens)
    for z in (46.0, 48.4):
        ust += box(0.6, 1.4, l0, l1, z - 0.25, z + 0.25)
    # hidrojet agzi: sandik altinda, alti duz
    yj = s * 29.0
    boru = hull(cylx(-1.8, 7.1, yj, 25.6, 3.7, 40), box(-1.8, 7.1, yj - 2.3, yj + 2.3, ZU, ZU + 0.5))
    boru += hull(cylx(-1.8, -0.8, yj, 25.6, 4.2, 40), box(-1.8, -0.8, yj - 2.6, yj + 2.6, ZU, ZU + 0.5))
    boru -= cylx(-3, 2.0, yj, 25.6, 2.8, 40)
    ust += boru ^ box(-5, 10, -50, 50, ZU, 40)
    koyu.append(cylx(1.8, 2.4, yj, 25.6, 3.0, 32))
    # sandik kapagi: mentese ve mandallar
    for y in (y0 + 6.0, y1 - 6.0):
        ust += box(-0.45, 0.1, y - 0.6, y + 0.6, 28.4, 31.0)
        civ_u.append(box(-0.5, 0.2, y - 0.65, y + 0.65, 28.4, 31.0))
    oluk_u.append(c_yz(kap - kap.offset(-0.55, JT), 0.45, 0.55))
ust += union(sonra)

# ------------------------------------------------------------ ETEKLER (+Y kurulur)
EY0, EY1 = HW + 0.13, HW + 1.73
PROFIL = [[6.6, 16.5], [132.0, 16.5], [141.0, 26.0], [141.0, 28.0], [119.0, 45.0], [8.5, 45.0], [6.6, 43.0]]
etek = xz(PROFIL, EY0, EY1)
oyma, oluk_e, civ_e = [], [], []


def yuz_sec(sec, d=0.4):
    oluk_e.append(c_xz(sec, EY1 - d - 0.1, EY1 - d))
    return c_xz(sec, EY1 - d, EY1 + 1)


for x in (38.0, 62.0, 86.0, 112.0):                                      # sac ekleri
    oyma.append(yuz_sec(rect(x - 0.3, 10, x + 0.3, 50)))
civata = [(x, z) for x in (10.0, 22.5, 34.5, 42.0, 58.0, 66.0, 82.0, 90.0, 108.5) for z in (19.5, 29.0, 41.5)]
civata += [(50.0, 29.0), (74.0, 29.0), (99.0, 29.0), (99.0, 41.5), (116.0, 41.5), (116.0, 29.0), (116.0, 19.5), (130.0, 19.5), (130.0, 29.0)]
for x, z in civata:
    oyma.append(yuz_sec(daire(x, z, 0.95, 16) - daire(x, z, 0.5, 12)))
    civ_e.append(c_xz(daire(x, z, 0.5, 12), EY1 - 0.3, EY1))
on = cs([(120.0, 18.5), (131.0, 18.5), (138.5, 26.5), (121.0, 40.0)])
oyma.append(yuz_sec((on - on.offset(-0.5, JT)) ^ rect(123.0, 0, 150, 60)))
oyma.append(yuz_sec(rect(8.0, 17.5, 128.0, 18.0)))
for x in (16.0, 50.0, 74.0):                                             # alt kenar kulplari
    oyma.append(yuz_sec(rect(x - 2.5, 40.0, x + 2.5, 40.7)))
for x in (24.0, 100.0):                                                  # ayak basamagi oyugu
    b = rect(x - 2.5, 21.0, x + 2.5, 25.0)
    oyma.append(yuz_sec(b - b.offset(-0.6, JT), 0.6))
etek -= union(oyma)
etekler, etek_renk = {}, {}
D_ET, K_ET = d_sect(1.8, 1.2), r_sect(4.4, 3.0)
for ad, s in (("etek_sol", 1), ("etek_sag", -1)):
    m = ayna(etek, s)
    # pim yukseklikleri farkli: etek ters, ters yuz ya da karsi tarafa takilamaz
    for xx, zz, sec, adk in ((30.0, 33.0, D_ET, "D pim"), (96.0, 26.0, K_ET, "dikdortgen pim")):
        def don(k, y0, xx=xx, zz=zz, s=s):
            return ayna(k.rotate([90, 0, 0]).translate([xx, y0, zz]), s)
        pin = don(peg(sec, 3.0 + 0.13, 0.4), EY0)
        yuva = don(socket(sec, 3.4), HW)
        J.append(Joint(f"{ad}: {adk}", ad, "ust_govde", pin, yuva, (0, s, 0)))
        m += pin
        ust -= yuva
    etekler[ad] = m

# ------------------------------------------------------------ KULE
K = KULE_Z
PROF_K = [[36.0, K], [83.0, K], [85.0, K + 2.5], [89.0, K + 10.5], [78.5, KULE_T], [33.5, KULE_T], [32.0, KULE_T - 1.5], [32.0, K + 4.5]]
PLAN_K = [[32.0, -21.0], [35.0, -24.0], [76.0, -24.0], [89.0, -17.0], [89.0, 17.0], [76.0, 24.0], [35.0, 24.0], [32.0, 21.0]]
kule = xz(PROF_K, -26, 26) ^ xy(PLAN_K, 0, 99)
# yan yuzlerin ust kenari iceri kirik
kule = kule ^ yz([[-24.0, K - 1], [24.0, K - 1], [24.0, KULE_T - 6.0], [21.0, KULE_T], [-21.0, KULE_T], [-24.0, KULE_T - 6.0]], 0, 100)
oyuk, ek, koyu_k, oluk_k, civ_k = [], [], [], [], []
dis = []                                   # oluklar acildiktan sonra eklenenler
# namlu yarigi
oyuk.append(box(52.0, 100.0, -10.7, 10.7, K + 6.0, 99))


def cerceve(x0, z0, x1, z1, r=1.6):
    s = rect(x0 + r, z0 + r, x1 - r, z1 - r).offset(r, JoinType.Round, 2.0, 24)
    return s - s.offset(-0.5, JoinType.Round, 2.0, 24)


def on_pah(c, d0, d1):
    """Kule alt on pahi: u = y, v = asagi kenardan yukari, d = disa."""
    a, b = 4.0, 8.0
    n = float(np.hypot(a, b))
    return c.extrude(d1 - d0).translate([0, 0, d0]).transform([[0, a / n, b / n, 85.0], [1, 0, 0, 0], [0, b / n, -a / n, K + 2.5]])


def kulp(x, z):
    return rect(x - 1.6, z - 0.35, x + 1.6, z + 0.35)


for s in (1, -1):
    # 2 ust kapak, 3 alt goz
    ciz = cerceve(34.5, K + 8.0, 52.0, KULE_T - 6.4) + cerceve(54.0, K + 8.0, 73.0, KULE_T - 6.4)
    for x0 in (36.0, 48.0, 60.0):
        ciz += cerceve(x0, K + 1.0, x0 + 11.0, K + 6.8, 1.0) + kulp(x0 + 5.5, K + 3.6)
    ciz += kulp(46.0, K + 10.5) + kulp(62.0, K + 10.5)
    oyuk.append(c_xz(ciz, *sorted((s * 23.55, s * 26))))
    oluk_k.append(c_xz(ciz, *sorted((s * 23.45, s * 23.55))))
    for x, z in [(x, z) for x in (36.3, 43.2, 50.2, 55.8, 63.5, 71.2) for z in (K + 9.7, KULE_T - 8.2)]:
        ek.append(cyly(x, z, s * 23.8, s * 24.45, 0.55, seg=12))
        civ_k.append(cyly(x, z, s * 24.05, s * 24.5, 0.6, seg=12))
    for x in (35.2, 71.8):                                                # mandallar
        for z in (K + 9.2, KULE_T - 7.6):
            dis.append(box(x - 0.5, x + 0.5, s * 23.5, s * 24.7, z - 1.1, z + 1.1))
    for k in range(4):                                                    # sis havanlari
        x = 68.0 + 3.5 * k
        yk = 24.0 if x <= 76.0 else 24.0 - (x - 76.0) * 7.0 / 13.0
        tup = cylz(0, 0, 0, 5.4, 1.35, seg=20) - cylz(0, 0, 4.2, 7, 0.75, seg=16)
        tup = tup.rotate([-38 * s, 0, 0]).translate([x, s * (yk - 0.1), K + 3.4])
        dip = cylz(0, 0, 0, 0.6, 1.35, seg=20).rotate([-38 * s, 0, 0]).translate([x, s * (yk - 0.1), K + 3.4])
        dis.append(hull(box(x - 1.4, x + 1.4, *sorted((s * (yk - 0.8), s * (yk - 0.1))), K, K + 6.4), dip) + tup)
        koyu_k.append(cylz(0, 0, 3.9, 5.5, 1.4, seg=20).rotate([-38 * s, 0, 0]).translate([x, s * (yk - 0.1), K + 3.4]))
    # on pah: kapak kenarlari (dik oluklar, desteksiz basilsin)
    for y in (10.8, 17.0):
        c = CrossSection.square([0.5, 10.0], True).translate([s * y, 4.0])
        oyuk.append(on_pah(c, -0.4, 1))
        oluk_k.append(on_pah(c, -0.5, -0.4))

# tavan: kapaklar, civatalar
for x0, x1, y0, y1 in ((36.0, 47.0, 11.2, 20.0), (36.0, 47.0, -20.0, -11.2), (60.0, 75.0, 11.2, 20.0), (60.0, 75.0, -20.0, -11.2)):
    d = rect(x0, y0, x1, y1)
    oyuk.append((d - d.offset(-0.5, JT)).extrude(1.0).translate([0, 0, KULE_T - 0.35]))
    oluk_k.append((d - d.offset(-0.5, JT)).extrude(0.1).translate([0, 0, KULE_T - 0.45]))
    for x in (x0 + 1.5, x1 - 1.5):
        for y in (y0 + 1.5, y1 - 1.5):
            ek.append(cylz(x, y, KULE_T - 0.05, KULE_T + 0.4, 0.55, seg=12))
for x in (50.0, 53.0, 56.0):
    oyuk.append(box(x, x + 1.0, 12.0, 19.0, KULE_T - 0.5, KULE_T + 1))
# arka yuz kapagi ve kulplar
d = rect(-17.0, K + 6.0, 17.0, KULE_T - 3.0)
oyuk.append(c_yz(d - d.offset(-0.55, JT), 31.0, 32.4))
oluk_k.append(c_yz(d - d.offset(-0.55, JT), 32.4, 32.5) + c_yz(rect(-0.3, K + 6.0, 0.3, KULE_T - 3.0), 32.35, 32.45))
for y in (-14.5, -5.0, 5.0, 14.5):
    for z in (K + 8.0, KULE_T - 5.0):
        ek.append(cylx(31.55, 32.1, y, z, 0.55, 12))
        civ_k.append(cylx(31.5, 31.9, y, z, 0.6, 12))
oyuk.append(c_yz(rect(-0.3, K + 6.0, 0.3, KULE_T - 3.0), 31.0, 32.35))
for y in (-8.0, 8.0):
    ek.append(box(31.5, 32.1, y - 2.0, y + 2.0, K + 11.0, K + 12.0))
# anten ve tabani (sag arka)
ek.append(box(30.0, 33.0, -20.0, -17.0, KULE_T - 6.0, KULE_T - 1.5) - xz([[29, KULE_T - 7], [32.1, KULE_T - 7], [29, KULE_T - 3.5]], -25, -10))
ek.append(cylz(31.0, -18.5, KULE_T - 2.0, KULE_T + 16.0, 0.65, seg=16))
koyu_k.append(cylz(31.0, -18.5, KULE_T - 1.4, KULE_T + 16.0, 0.75, seg=16))
ek.append(cylz(35.0, 19.0, KULE_T - 0.05, KULE_T + 3.0, 1.0, 0.8, 20))        # ruzgar/GPS algilayici
kule += union(ek)
kule -= union(oyuk)
kule += union(dis)

# kule mili (govdede) ve yuvasi
mil = peg(CrossSection.circle(5.0, 64), 4.5, 0.6).translate([KULE_X, 0, K])
ust += mil
kule_yuva = socket(CrossSection.circle(5.0, 64), 5.0).translate([KULE_X, 0, K])
kule -= kule_yuva
J.append(Joint("kule: yuvarlak mil (doner)", "kule", "ust_govde", mil, kule_yuva, (0, 0, 1)))

# ------------------------------------------------------------ NAMLU (yerel: u ileri, w yan, v yukari; v=0 duz alt yuz)
ACI, PU, PZ = 36.0, 62.0, K + 6.5        # yukselis ve alt yuzun gectigi nokta


def yerlestir(m):
    return m.rotate([0, -ACI, 0]).translate([PU, 0, PZ])


UC = 66.0                                  # kiris ucu
kiris = xz([[0, 0], [UC, 0], [UC, 6.0], [27.0, 11.0], [18.0, 14.0], [6.0, 14.0], [0, 8.0]], -20, 20)
kiris = kiris ^ xy([[0, -8.2], [24.0, -8.2], [28.0, -7.0], [UC, -5.4], [UC, 5.4], [28.0, 7.0], [24.0, 8.2], [0, 8.2]], -1, 30)
# dip yan kulaklari (havalandirma yuzlu)
for s in (1, -1):
    kulak = hull(box(13.0, 25.0, *sorted((s * 7.0, s * 8.0)), 3.0, 13.0), box(15.0, 23.0, *sorted((s * 7.0, s * 10.4)), 5.0, 11.0))
    kiris += kulak
    for v in (6.6, 8.0, 9.4):
        kiris -= box(17.0, 21.0, *sorted((s * 9.7, s * 12)), v - 0.3, v + 0.3)
# kafes yanaklari: ucgen gozler
goz = []
x = 27.0
k = 0
while x < UC - 9.0:
    h = 6.0 + (UC - x - 7.0) * 5.0 / 39.0
    g = min(6.0, UC - 5.0 - x)
    tri = [(x, 1.3), (x + g, 1.3), (x + g / 2, h - 2.4)] if k % 2 == 0 else [(x, h - 2.4), (x + g, h - 2.4), (x + g / 2, 1.3)]
    goz.append(xz(tri, -20, 20))
    x += g * 0.66 + 0.6
    k += 1
goz = union(goz)
ic_kor = box(20.0, UC, -3.6, 3.6, -1, 30)
kafes_oyuk = (goz - ic_kor)
kiris -= kafes_oyuk
# ust yuz ek cizgileri ve civatalar
namlu_ek = []
for u in (34.0, 50.0):
    h = 6.0 + (UC - u) * 5.0 / 39.0
    kiris -= box(u - 0.3, u + 0.3, -20, 20, h - 0.45, h + 3)
for u in (30.0, 42.0, 57.0):
    for y in (-3.6, 3.6):
        h = 6.0 + (UC - u) * 5.0 / 39.0
        namlu_ek.append(cylz(u, y, h - 0.6, h + 0.4, 0.55, seg=12))
# cift 35 mm namlu
BY, BV = 3.0, 1.35
duz = box(0, 200, -20, 20, 0, 40)


def silindir(u0, u1, y, r, v=BV):
    return cylx(u0, u1, y, v, r, 32) ^ duz


namlular, agizlar = [], []
for y in (-BY, BY):
    n = silindir(UC - 2, UC + 10.0, y, 1.75) + silindir(UC + 9.9, UC + 22.0, y, 1.2)
    a = silindir(UC + 17.0, UC + 27.0, y, 1.8) - cylx(UC + 25.0, UC + 30, y, BV, 0.7, 16)
    for u in (UC + 18.6, UC + 20.8, UC + 23.0):
        a -= cyly(u, BV + 0.1, y - 4, y + 4, 0.55, seg=12)
    namlular.append(n)
    agizlar.append(a)
    namlular.append(box(UC - 0.1, UC + 4.0, y - 1.9, y + 1.9, 0, 3.6))
kopru = box(UC + 11.0, UC + 12.6, -BY, BY, 0, 1.6)
namlu_y = kiris + union(namlu_ek) + union(namlular) + union(agizlar) + kopru
namlu = yerlestir(namlu_y)

# kulede kama bicimli besik: ust yuzu namlunun alt yuzu
besik = yerlestir(box(-6.0, 24.0, -8.6, 8.6, -30, -CL)) ^ box(52.0, 84.0, -10.7, 10.7, K + 5.9, 99)
kule += besik
NAM_SEC = r_sect(6.0, 4.0)


def egik_gecme(m):
    return yerlestir(m.translate([10.0, 0, 0]))


nam_pin = egik_gecme(peg(NAM_SEC, 4.0 + CL, 0.5).translate([0, 0, -CL]) + NAM_SEC.extrude(1.0).translate([0, 0, -CL - 1.0]))
nam_yuva = egik_gecme(socket(NAM_SEC, 4.4))
kule += nam_pin
namlu -= nam_yuva
J.append(Joint("namlu: dikdortgen pim (egik)", "namlu", "kule", nam_pin, nam_yuva,
               (-float(np.sin(np.radians(ACI))), 0, float(np.cos(np.radians(ACI))))))

# ------------------------------------------------------------ OPTIK VE TAKIP RADARI (kulede doner)
SX, ST = 44.0, KULE_T
ZM = ST + 12.5                              # radar ve kamera eksen yuksekligi
sens = cylz(SX, 0, ST, ST + 2.2, 7.0, seg=48)
sens += hull(box(SX - 4.5, SX + 4.0, -5.0, 5.0, ST + 2.0, ST + 2.1), box(SX - 4.5, SX + 4.0, -4.0, 4.0, ST + 9.0, ST + 9.1))
# kamera kutusu (sag, -Y)
eo = hull(box(SX - 4.0, SX + 3.5, -5.0, -1.0, ST + 4.0, ST + 4.1), box(SX - 4.5, SX + 4.0, -10.5, -2.0, ST + 9.5, ST + 9.6),
          box(SX - 4.5, SX + 4.0, -10.5, -2.0, ST + 17.5, ST + 17.6), box(SX - 3.5, SX + 3.0, -9.5, -2.0, ST + 18.9, ST + 19.0))
# radar tamburu (sol, +Y)
tambur = cylx(SX - 2.0, SX + 6.5, 4.6, ZM, 6.8, 64) + cylx(SX + 6.4, SX + 7.2, 4.6, ZM, 6.8, 64) - (
    cylx(SX + 6.6, SX + 9, 4.6, ZM, 6.0, 64) - cylx(SX + 6, SX + 9, 4.6, ZM, 5.4, 64))
tambur += cylx(SX - 4.5, SX - 1.9, 4.6, ZM, 4.8, 48)
alt_destek = hull(box(SX - 2.0, SX + 5.0, 3.6, 5.6, ST + 1.9, ZM - 9.6),       # tambur alti 45 derece
                  cylx(SX - 2.0, SX + 6.5, 4.6, ZM, 6.8, 64))
sens += eo + tambur + alt_destek
LENS = ((-7.6, ST + 14.6, 2.0), (-4.2, ST + 11.2, 1.1), (-7.8, ST + 10.6, 0.8))
cam_s = []
for y, z, r in LENS:
    sens += cylx(SX + 3.9, SX + 4.7, y, z, r + 0.6, 32)
    sens -= cylx(SX + 3.9, SX + 6, y, z, r, 32)
    cam_s.append(cylx(SX + 3.5, SX + 3.95, y, z, r, 32))
d = rect(SX - 3.3, ST + 10.5, SX + 2.8, ST + 16.8)                       # yan kapak
sens -= c_xz(d - d.offset(-0.45, JT), -11.5, -10.1)
sens += cylz(SX + 3.0, 10.2, ZM - 0.5, ZM + 4.0, 0.9, seg=16) + box(SX + 2.1, SX + 3.9, 9.0, 10.6, ZM - 0.5, ZM + 0.9)
pim_s = peg(CrossSection.circle(2.5, 48), 4.0, 0.5).translate([SX, 0, ST])
yuva_s = socket(CrossSection.circle(2.5, 48), 4.4).translate([SX, 0, ST])
kule += pim_s
sensor = sens - yuva_s
J.append(Joint("sensor: yuvarlak pim (doner)", "sensor", "kule", pim_s, yuva_s, (0, 0, 1)))

# ------------------------------------------------------------ govde gecmeleri
D_GOV, K_GOV = d_sect(3.5, 2.4).rotate(90), r_sect(6.0, 10.0)
g = [dik_gecme("ust_govde: arka D pim", "ust_govde", "alt_govde", D_GOV, 30.0, 0, ZU),
     dik_gecme("ust_govde: on dikdortgen pim", "ust_govde", "alt_govde", K_GOV, 108.0, 0, ZU)]
J += g
for j in g:
    alt += j.pin
    ust -= j.yuva
for j in J:
    if j.es == "alt_govde" and j.parca.startswith("palet"):
        alt -= j.yuva
namlu = union(p for p in namlu.decompose() if p.volume() > 1)
kule = union(p for p in kule.decompose() if p.volume() > 1)

# ------------------------------------------------------------ kamuflaj
# Uc renk: yesil zemin, kahverengi ve koyu gri. Lekeler uc boyutlu oldugu icin kenardan tavana donerek gecer.
# (x, y, z, rx, ry, rz)
KAHVE = [(17, 37, 27, 11, 9, 13), (68, 36, 44, 15, 13, 9), (119, 37, 24, 12, 9, 13), (30, -37, 36, 13, 9, 12),
         (84, -37, 22, 10, 9, 13), (128, -34, 33, 13, 12, 10), (20, 8, 44, 13, 13, 7), (103, -12, 44, 15, 12, 8),
         (40, 22, 62, 13, 11, 10), (77, -23, 57, 14, 10, 10), (86, 9, 72, 10, 13, 9), (108, -2, 92, 11, 10, 9),
         (138, 14, 20, 9, 14, 8), (52, 24, 13, 12, 8, 8), (100, -24, 12, 13, 8, 8), (5, -20, 35, 8, 13, 12)]
KOYU_L = [(45, 37, 30, 9, 10, 17), (97, 35, 43, 11, 14, 14), (8, -34, 45, 12, 12, 9), (60, -36, 40, 12, 12, 15),
          (106, -37, 24, 9, 9, 15), (129, 9, 36, 14, 10, 8), (38, -16, 44, 13, 12, 7), (86, 27, 44, 10, 10, 7),
          (55, -12, 66, 13, 12, 8), (73, 24, 54, 9, 9, 13), (97, 3, 82, 12, 12, 9), (34, -23, 55, 9, 9, 10),
          (16, 22, 16, 9, 9, 10), (75, -24, 14, 11, 8, 9), (4, 18, 30, 8, 11, 10)]


def lekeler(lst):
    kova = {}                                                            # 10 mm'lik (x, y) karesine yakin lekeler

    def alan(x, y, z):
        anahtar = (int(x // 10), int(y // 10))
        yakin = kova.get(anahtar)
        if yakin is None:
            u, v = anahtar[0] * 10 + 5, anahtar[1] * 10 + 5
            yakin = kova[anahtar] = [e for e in lst if abs(u - e[0]) < 1.5 * e[3] + 5 and abs(v - e[1]) < 1.5 * e[4] + 5]
        en = 4.0
        for a, b, c, p, q, t in yakin:
            d = ((x - a) / p) ** 2 + ((y - b) / q) ** 2 + ((z - c) / t) ** 2
            if d < en:
                en = d
        return (1.0 - math.sqrt(en) + 0.2 * math.sin(0.23 * x + 0.17 * z + 1.0) * math.sin(0.21 * y - 0.19 * x)
                + 0.12 * math.sin(0.33 * z + 0.29 * y + 0.11 * x))
    return Manifold.level_set(alan, [-10, -45, 0, 150, 45, 114], 1.4)


kahve, koyu_leke = lekeler(KAHVE), lekeler(KOYU_L)


def adalar(m, hacim, en_kucuk=12.0):
    """m yuzeyinde hacmin icinde veya disinda kalan kucuk boya adaciklarinin kutulari."""
    m = m.as_original()
    kutular = []
    for parca in (m ^ hacim, m - hacim):
        g = parca.to_mesh()
        v = np.asarray(g.vert_properties)[:, :3]
        t = np.asarray(g.tri_verts)
        yuz = np.zeros(len(t), bool)                                    # m'nin kendi yuzeyinden gelen ucgenler
        sinir = list(g.run_index)
        for i, kimlik in enumerate(g.run_original_id):
            if kimlik == m.original_id():
                yuz[sinir[i] // 3:sinir[i + 1] // 3] = True
        t = t[yuz]
        _, es = np.unique(v.round(3), axis=0, return_inverse=True)
        kok = list(range(len(v)))

        def bul(i):
            while kok[i] != i:
                kok[i] = kok[kok[i]]
                i = kok[i]
            return i
        for a, b, c in es.reshape(-1)[t]:
            kok[bul(b)] = bul(a)
            kok[bul(c)] = bul(a)
        alan = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) / 2
        grup = np.array([bul(es.reshape(-1)[a]) for a in t[:, 0]])
        for k in np.unique(grup):
            if alan[grup == k].sum() < en_kucuk:
                p = v[t[grup == k]].reshape(-1, 3)
                lo, hi = p.min(0) - 0.05, p.max(0) + 0.05
                kutular.append(box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    return kutular


def temiz(m, hacim):
    """Kucuk adaciklari cevresindeki renge katar."""
    for _ in range(3):
        k = adalar(m, hacim)
        if not k:
            break
        k = union(k)
        hacim = (hacim - k) + (k - hacim)
    return hacim


def boya(m, ozel, oluk=(), civ=(), ana="yesil"):
    out, kalan = {}, m
    for renk, hacim in ozel + [("oluk", union(oluk)), ("civata", union(civ))]:
        p = kalan ^ hacim
        out[renk] = out.get(renk, Manifold()) + p
        kalan -= p
    for renk, hacim in (("koyugri", temiz(m, koyu_leke)), ("kahve", temiz(m, kahve - koyu_leke))):
        p = kalan ^ hacim
        out[renk] = p
        kalan -= p
    out[ana] = kalan
    return out


for ad, s in (("etek_sol", 1), ("etek_sag", -1)):
    etek_renk[ad] = boya(etekler[ad], [], [ayna(m, s) for m in oluk_e], [ayna(m, s) for m in civ_e])

PARCALAR = {
    "alt_govde": (alt, boya(alt, [])),
    "palet_sol": (birim["palet_sol"], birim_renk["palet_sol"]),
    "palet_sag": (birim["palet_sag"], birim_renk["palet_sag"]),
    "ust_govde": (ust, boya(ust, [("cam", union(cam)), ("krem", union(krem)), ("kirmizi", union(kirmizi)), ("koyu", union(koyu) + mil)], oluk_u, civ_u)),
    "etek_sol": (etekler["etek_sol"], etek_renk["etek_sol"]),
    "etek_sag": (etekler["etek_sag"], etek_renk["etek_sag"]),
    "kule": (kule, boya(kule, [("koyu", union(koyu_k) + nam_pin + pim_s)], [union(oluk_k) - union(dis)], civ_k)),
    "namlu": (namlu, boya(namlu, [("koyu", yerlestir(union(agizlar) + union(namlular) + kopru)
                                   + yerlestir(kafes_oyuk ^ box(0, UC, -3.9, 3.9, 0, 30)))])),
    "sensor": (sensor, {"cam": sensor ^ union(cam_s), "yesil": sensor - union(cam_s)}),
}
TERS = [[float(np.cos(np.radians(ACI))), 0, float(np.sin(np.radians(ACI)))], [0, 1, 0],
        [-float(np.sin(np.radians(ACI))), 0, float(np.cos(np.radians(ACI)))]]
STL = {"1_alt_govde": (alt, DIK), "2_palet_sol": (birim["palet_sol"], YATIK(1)), "3_palet_sag": (birim["palet_sag"], YATIK(-1)),
       "4_ust_govde": (ust, DIK), "5_etek_sol": (etekler["etek_sol"], [[1, 0, 0], [0, 0, 1], [0, -1, 0]]),
       "6_etek_sag": (etekler["etek_sag"], [[1, 0, 0], [0, 0, -1], [0, 1, 0]]),
       "7_kule": (kule, DIK), "8_namlu": (namlu, TERS), "9_sensor": (sensor, DIK)}

# ------------------------------------------------------------ stand
CUKUR, KAL = 1.0, 4.0
levha, kab = stand_levha(-5.0, 153.0, -52.0, 46.0, CUKUR, KAL, "KORKUT")
iz = (birim["palet_sol"] ^ box(-10, 170, WIN - 0.5, WOUT + 0.5, -1, CUKUR)).bounding_box()
for s in (1, -1):
    levha -= box(iz[0] - 0.25, iz[3] + 0.25, *sorted((s * (WIN - 0.25), s * (WOUT + 0.25))), 0.0, 5.0)
STL["10_stand"] = (levha + kab, DIK)


M = {"ad": "korkut", "parcalar": PARCALAR, "stl": STL, "stand_renk": {"stand": levha, "beyaz": kab}, "stand_alt": CUKUR - KAL - 0.02,
     "merkez": [75, 0, 45],
     "explode": {"alt_govde": [0, 0, 0], "palet_sol": [0, 32, 0], "palet_sag": [0, -32, 0], "ust_govde": [0, 0, 32],
                 "etek_sol": [0, 56, 32], "etek_sag": [0, -56, 32], "kule": [0, 0, 70], "namlu": [28, 0, 102], "sensor": [-16, 0, 108]},
     "shots": [["render_34.png", [520, -330, 235], [74, 0, 46], 85, 0, [1600, 1200], 1, 0],
               ["render_yan.png", [74, -800, 55], [74, 0, 55], 0, 178, [1600, 1100], 0, 0],
               ["render_on.png", [800, 0, 55], [74, 0, 55], 0, 112, [1400, 1400], 0, 0],
               ["render_arka.png", [-800, 0, 55], [74, 0, 55], 0, 112, [1400, 1400], 0, 0],
               ["render_ust.png", [74, 0, 800], [74, 0, 0], 0, 176, [1600, 900], 0, 0],
               ["render_stand.png", [470, -360, 270], [74, -3, 42], 80, 0, [1600, 1200], 1, 1],
               ["render_detay_on.png", [330, -150, 120], [112, 0, 40], 105, 0, [1600, 1100], 1, 0],
               ["render_detay_ust.png", [-110, -190, 250], [62, 0, 58], 80, 0, [1600, 1200], 1, 0]],
     "parcalar_cam": [[560, -520, 430], [70, 0, 90], 58],
     "kesitler": [(["alt_govde", "ust_govde"], box(-20, 160, 0, 60, -5, 80), 0, [0, 0, 0]),
                  (["alt_govde", "palet_sol", "palet_sag", "ust_govde", "etek_sol", "etek_sag"], box(96.6, 98.0, -50, 50, -5, 60), 90, [215, 0, 0]),
                  (["ust_govde", "kule", "namlu", "sensor"], box(-20, 180, -0.8, 0.8, 30, 160), 0, [305, 0, 0])],
     "montaj_cam": [[228, -900, 55], [228, 0, 55], 480]}

if __name__ == "__main__":
    yaz(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(__file__)), M)
