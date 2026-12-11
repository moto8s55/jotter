"""Render a photoreal leather jotter frame (leather, pockets, brass corners) as RGBA PNG.

Geometry is in CSS px of a 390x844 iPhone screen, rendered at S x scale.
Everything is built from height maps lit with a simple diffuse + specular model.
"""
import sys
import numpy as np
import cv2

S = 3
W, H = 390 * S, 844 * S
JX, JY, JW, JH = 14, 118, 362, 598
PX, PY, PW, PH = JX + 11, JY + 16, JW - 22, JH - 29
PK = 94          # pocket leg
ARM, T = 70, 11   # metal corner arm length and thickness
rng = np.random.default_rng(7)

ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
x = (xs + 0.5) / S
y = (ys + 0.5) / S


def sd_rrect(x0, y0, w, h, r):
    cx, cy = x0 + w / 2, y0 + h / 2
    qx = np.abs(x - cx) - (w / 2 - r)
    qy = np.abs(y - cy) - (h / 2 - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def cov(sd):  # antialiased coverage from signed distance (css px)
    return np.clip(0.5 - sd * S, 0, 1)


def blur(a, sigma_px):
    s = sigma_px * S
    k = int(s * 3) * 2 + 1
    return cv2.GaussianBlur(a, (k, k), s)


def noise(sigma_px):
    n = blur(rng.standard_normal((H, W)).astype(np.float32), sigma_px)
    return n / (n.std() + 1e-6)


def roll(d, w):  # rounded edge profile 0..1 over distance w
    t = np.clip(d / w, 0, 1)
    return np.sqrt(1 - (1 - t) ** 2)


sd_out = sd_rrect(JX, JY, JW, JH, 5)
sd_win = sd_rrect(PX, PY, PW, PH, 1)
m_out = cov(sd_out)
m_win = cov(sd_win)
d_out = np.maximum(-sd_out, 0)      # inward from outer edge
d_in = np.maximum(sd_win, 0)        # outward from window edge

# ---- pockets -------------------------------------------------------------
corners = [(PX, PY, 1, 1), (PX + PW, PY, -1, 1), (PX + PW, PY + PH, -1, -1), (PX, PY + PH, 1, -1)]
dh = np.full((H, W), -1e3, np.float32)  # distance inside pocket from hypotenuse
for cx, cy, sx, sy in corners:
    lx, ly = (x - cx) * sx, (y - cy) * sy
    inside = (lx > -2) & (ly > -2)
    d = (PK - (lx + ly)) / np.sqrt(2)
    dh = np.where(inside, np.maximum(dh, d), dh)
m_pk = np.clip(dh * S + 0.5, 0, 1) * m_win

# ---- metal corners ---------------------------------------------------------
clasp_w = np.zeros((H, W), np.float32)
cap_h = np.zeros((H, W), np.float32)
m_cap = np.zeros((H, W), np.float32)
engr = np.clip(noise(0.6) * 0.5 + noise(1.8) * 0.9, -3, 3)
engr = np.clip((np.abs(np.sin(engr * 2.0)) - 0.8) * 5, 0, 1)  # wavy scroll-like marks
ocorners = [(JX, JY, 1, 1), (JX + JW, JY, -1, 1), (JX + JW, JY + JH, -1, -1), (JX, JY + JH, 1, -1)]
TR_, TAPER, RO = 6.0, 14.0, 11.0   # narrower band at the bend (it wraps the edge), taper, outer radius
for cx, cy, sx, sy in ocorners:
    a = (x - cx) * sx + 1.0   # distance from vertical edge (plate wraps 1px over the edge)
    b = (y - cy) * sy + 1.0
    in_c = (a < RO) & (b < RO)
    Do = np.where(in_c, RO - np.hypot(RO - a, RO - b), np.minimum(a, b))   # distance in from the outer edge
    m = np.maximum(a, b)                                                    # distance along from the corner
    t = np.clip((m - RO * 0.6) / TAPER, 0, 1); t = t * t * (3 - 2 * t)
    w = TR_ + (T - TR_) * t                                                 # band width
    near = (a < ARM + 2) & (b < ARM + 2) & (a > -2) & (b > -2)
    mm = np.clip(Do * S + 0.5, 0, 1) * np.clip((w - Do) * S + 0.5, 0, 1) * np.clip((ARM - m) * S + 0.5, 0, 1) * near
    din = np.minimum(w - Do, ARM - m)
    # flat plate: rounded where it bends over the outer edge, small bevel on the inner edge and ends
    hh = 1.6 + 2.0 * roll(np.maximum(Do, 0), 2.2) * roll(np.maximum(din, 0), 0.9) + 0.25 * np.sin(np.clip(Do / np.maximum(w, 1e-3), 0, 1) * np.pi)
    face = np.clip((Do - 1.6) * 2, 0, 1) * np.clip((din - 0.6) * 2, 0, 1)
    cap_h = np.maximum(cap_h, hh * mm)
    clasp_w = np.maximum(clasp_w, face * mm)
    m_cap = np.maximum(m_cap, mm)

# ---- height maps -----------------------------------------------------------
grain = 0.45 * noise(11.0) + 2.2 * noise(32.0)
crease = np.clip(np.abs(noise(9.0)) - 2.0, 0, 2) * 0.25
pk_near = np.clip(dh + 3, 0, 1)
h_lea = 3.0 * roll(d_out, 5.0) * np.maximum(roll(d_in, 2.2), pk_near)
h_lea -= 0.55 * np.exp(-((d_out - 3.6) ** 2) / (2 * 0.45 ** 2))          # groove along outer edge
h_pk = 3.0 * roll(d_out + 99, 1) * 0 + 1.6 + 1.4 * roll(dh, 4.5) + 0.8 * np.sin(np.clip(dh / (PK / 1.414), 0, 1) * np.pi)
h_pk -= 0.45 * np.exp(-((dh - 4.2) ** 2) / (2 * 0.4 ** 2))                # groove along pocket edge
leather = np.clip(m_out - m_win, 0, 1)
# --- wear: cordovan rolls (soft ripples from flexing) ---
rolls = np.zeros((H, W), np.float32)
for (rx, ry, ang, ln, amp) in [(JX + 5, JY + 230, 90, 120, 0.9), (JX + JW - 5, JY + 380, 90, 140, 0.8),
                               (JX + 150, JY + 7, 0, 90, 0.6), (JX + 210, JY + JH - 6, 0, 110, 0.7),
                               (PX + 40, PY + 40, 45, 50, 0.5), (PX + PW - 40, PY + PH - 40, 45, 55, 0.5)]:
    t = np.deg2rad(ang)
    u = (x - rx) * np.cos(t) + (y - ry) * np.sin(t)      # along the roll
    w_ = -(x - rx) * np.sin(t) + (y - ry) * np.cos(t)
    env = np.exp(-(u / (ln / 2)) ** 2 * 2) * np.exp(-(w_ / 10) ** 2)
    rolls += amp * env * np.sin(u / 4.5 + 0.8 * np.sin(u / 17))
# --- wear: fine scratches (drawn as polylines) ---
scr = np.zeros((H, W), np.uint8)
for _ in range(110):
    cx0 = rng.uniform(JX, JX + JW); cy0 = rng.uniform(JY, JY + JH)
    ang = rng.uniform(0, np.pi); L_ = rng.uniform(4, 22); bend = rng.uniform(-0.04, 0.04)
    pts = []
    for k in range(12):
        tt = k / 11 * L_
        a2 = ang + bend * tt
        pts.append([(cx0 + np.cos(a2) * tt) * S, (cy0 + np.sin(a2) * tt) * S])
    cv2.polylines(scr, [np.int32(pts)], False, int(rng.uniform(90, 255)), 1, cv2.LINE_AA)
scr = scr.astype(np.float32) / 255 * leather
Hm = leather * h_lea + m_pk * h_pk + (grain - crease + rolls) * np.maximum(leather, m_pk) - 0.15 * scr
Hm = Hm * (1 - m_cap) + (cap_h - 0.25 * engr * clasp_w + 2.5) * m_cap
Hm = cv2.GaussianBlur(Hm.astype(np.float32), (3, 3), 0.6)

gy, gx = np.gradient(Hm * S)  # heights in css px -> slope per pixel
nz = np.ones_like(Hm)
N = np.stack([-gx, -gy, nz * 1.0], -1)
N /= np.linalg.norm(N, axis=-1, keepdims=True)
L = np.array([-0.30, -0.55, 0.78]); L /= np.linalg.norm(L)
V = np.array([0, 0, 1.0])
Hv = (L + V) / np.linalg.norm(L + V)
ndl = np.clip(N @ L, 0, 1)
ndh = np.clip(N @ Hv, 0, 1)

# ---- leather shading -------------------------------------------------------
edge_wear = np.clip(np.exp(-d_out / 1.8) * 1.1 + np.exp(-np.maximum(dh, 0) / 1.2) * 0.6 * m_pk, 0, 1)
edge_wear *= np.clip(0.7 + 0.3 * noise(6.0), 0, 1)
corner_rub = np.zeros_like(Hm)
for cx, cy, _, _ in ocorners:
    corner_rub += np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * 26.0 ** 2))
edge_wear = np.clip(edge_wear * 1.4 * np.clip(0.35 + 0.45 * noise(1.2) + 0.5 * noise(6.0), 0, 1.4), 0, 1)
wear = np.clip(edge_wear * 0.85 + corner_rub * 0.55 * np.clip(0.5 + 0.6 * noise(3.0), 0, 1) + scr * 0.7, 0, 1)
haze = np.clip(0.25 + 0.45 * noise(20.0), 0, 1) * 0.5 + corner_rub * 0.4 + 0.3 * np.exp(-((y - (JY + JH * 0.55)) / 90) ** 2) * np.exp(-((x - (JX + JW)) / 30) ** 2)
alb = np.array([0.016, 0.010, 0.010]) * (1 + 0.06 * noise(14.0))[..., None]
alb = alb * (1 - wear[..., None]) + np.array([0.24, 0.10, 0.055]) * wear[..., None]
sheen = 0.06 * ndh ** 3 + 0.35 * ndh ** 45 + 1.1 * ndh ** 260
spec_l = (1.0 - 0.45 * wear) * (1 - 0.55 * np.clip(haze, 0, 1))
Hs = cv2.GaussianBlur(Hm, (0, 0), 1.5 * S)
gy2, gx2 = np.gradient(Hs * S)
Ns = np.stack([-gx2, -gy2, np.ones_like(Hs)], -1); Ns /= np.linalg.norm(Ns, axis=-1, keepdims=True)
Rl = 2 * (Ns[..., 2:3]) * Ns - V
band = np.exp(-((Rl[..., 1] + 0.32 + 0.25 * Rl[..., 0]) ** 2) / (2 * 0.11 ** 2))      # soft window reflection
band2 = np.exp(-((Rl[..., 0] + 0.30) ** 2 + (Rl[..., 1] + 0.45) ** 2) / (2 * 0.12 ** 2))
ndh_s = np.clip(Ns @ Hv, 0, 1)
sheen = 0.06 * ndh ** 3 + 0.35 * ndh_s ** 45 + 1.1 * ndh_s ** 260
gloss = 0.20 * band + 0.16 * band2
col_l = alb * (0.25 + 0.7 * ndl)[..., None] + ((sheen + gloss) * spec_l)[..., None] * np.array([0.92, 0.84, 0.82])

# ---- brass shading ----------------------------------------------------------
R = 2 * (N[..., 2:3]) * N - V          # reflect view vector
env = np.clip(0.45 - 1.25 * R[..., 1] - 0.55 * R[..., 0], 0, 1)
dark = np.array([0.13, 0.085, 0.03]); bright = np.array([1.0, 0.84, 0.50])
brass = dark + (bright - dark) * (env ** 1.4)[..., None]
patina = np.clip(0.5 + 0.5 * noise(2.5), 0, 1)
brass *= (1 - 0.6 * engr * clasp_w)[..., None] * (0.85 + 0.25 * patina)[..., None]
# top corners catch more light (look silvery in the photo)
top_tint = np.clip((PY + 60 - y) / 60, 0, 1)
brass = brass * (1 - 0.45 * top_tint[..., None]) + np.array([0.96, 0.95, 0.90]) * (0.6 * top_tint * env)[..., None]
col_b = brass + (1.6 * ndh ** 60)[..., None] * np.array([1, 0.97, 0.9])

# cap cast shadow onto leather
cap_sh = blur(np.roll(np.roll(m_cap, int(1.2 * S), 0), int(0.8 * S), 1), 1.2)
col_l *= (1 - 0.65 * cap_sh * (1 - m_cap))[..., None]
# pocket edge shadow onto pocket base is implicit; frame rim shadow onto leather near caps done

col_l = col_l + (0.13 * scr)[..., None] * np.array([0.95, 0.75, 0.6]) + (0.045 * np.clip(haze, 0, 1) * (0.4 + 0.6 * ndl))[..., None] * np.array([0.9, 0.8, 0.75])
col = col_l * (1 - m_cap[..., None]) + col_b * m_cap[..., None]

# ---- alpha + shadows on paper / background ------------------------------
solid = np.clip(leather + m_pk + m_cap, 0, 1)
win_free = np.clip(m_win - m_pk, 0, 1)
sh_paper = 0.42 * np.exp(-d_in * 0) * 0
inner = np.maximum(-sd_win, 0)  # inside window distance from edge
sh_paper = 0.38 * np.exp(-inner / 2.2)
sh_pk = 0.55 * np.exp(-np.maximum(-dh, 0) / 2.6) * (dh < 0)
paper_shadow = np.clip(np.maximum(sh_paper, sh_pk), 0, 0.6) * win_free
drop = blur(np.roll(m_out, int(7 * S), 0), 9.0) * 0.65 + blur(np.roll(m_out, int(1.5 * S), 0), 1.5) * 0.5
drop = np.clip(drop, 0, 0.85) * (1 - m_out)
# paper fibre texture and soft light falloff, as a translucent overlay on the window
pn = 0.8 * noise(0.35) + 0.2 * noise(1.2)
light = np.clip(((x - PX) / PW * -0.5 + (y - PY) / PH * -0.8) + 0.6, -1, 1) * 0.05
g = pn * 0.012 + light
g_c = (g > 0).astype(np.float32)
g_a = np.abs(g) * win_free
sh_a = paper_shadow + drop
over_a = np.clip(sh_a + g_a * (1 - sh_a), 0, 1)
over_c = (g_c * g_a * (1 - sh_a)) / np.maximum(over_a, 1e-4)
a = np.clip(solid + over_a * (1 - solid), 0, 1)
rgb = np.where(solid[..., None] > 0, col, over_c[..., None] * np.ones(3))
# un-premultiply: shadows are black; solid pixels keep colour
rgb = np.clip(rgb, 0, 1)
out = np.dstack([rgb[..., ::-1], a[..., None]])  # BGR + A
out = (out * 255 + 0.5).astype(np.uint8)
cv2.imwrite(sys.argv[1], out)
print('ok', out.shape)
