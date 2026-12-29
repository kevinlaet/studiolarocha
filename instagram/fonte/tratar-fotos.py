# Tratamento "foto profissional" das fotos da sala, a partir das originais enviadas:
# 1) tira o ruído/compressão; 2) endireita as linhas verticais (paredes, portas, maca);
# 3) branco neutro, luz mais aberta, cor viva sem exagero; 4) contraste local e nitidez.
import sys, math, numpy as np, cv2

def verticais(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    seg = lsd.detect(g)[0]
    out = []
    if seg is None: return out
    for x1, y1, x2, y2 in seg.reshape(-1, 4):
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
        if L < img.shape[0] * 0.05: continue
        ang = abs(math.degrees(math.atan2(dx, dy)))
        ang = min(ang, 180 - ang)
        if ang < 15: out.append((x1, y1, x2, y2, L))
    return out

def ponto_fuga(segs, w, h):
    # ponto de fuga das verticais (mínimos quadrados ponderados pelo comprimento), em coordenadas centradas
    A, b, W = [], [], []
    for x1, y1, x2, y2, L in segs:
        p1 = np.array([x1 - w / 2, y1 - h / 2, 1.0]); p2 = np.array([x2 - w / 2, y2 - h / 2, 1.0])
        l = np.cross(p1, p2); n = math.hypot(l[0], l[1]); l = l / n
        A.append(l[:2]); b.append(-l[2]); W.append(L)
    A, b, W = np.array(A), np.array(b), np.array(W)
    best = None
    for _ in range(3):  # tira as linhas que não concordam (bordas inclinadas de verdade)
        sw = np.sqrt(W)
        v, *_ = np.linalg.lstsq(A * sw[:, None], b * sw, rcond=None)
        r = np.abs(A @ v - b)
        keep = r < max(np.percentile(r, 70), 3.0)
        A, b, W = A[keep], b[keep], W[keep]; best = v
    return best

def endireita(img, forca=0.7):
    h, w = img.shape[:2]
    segs = verticais(img)
    if len(segs) < 6: return img, None
    v = ponto_fuga(segs, w, h)
    vx, vy = v
    if abs(vy) < h * 1.2:  # perspectiva forte demais para ser verdade: não mexe
        return img, None
    k = forca
    a, bb = -vx / (vx * vx + vy * vy) * k, -vy / (vx * vx + vy * vy) * k
    T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1.0]])
    P = np.array([[1, 0, 0], [0, 1, 0], [a, bb, 1.0]])
    # depois da projeção, gira para as verticais ficarem em pé
    rot = math.atan2(vx, vy) * k
    R = np.array([[math.cos(rot), -math.sin(rot), 0], [math.sin(rot), math.cos(rot), 0], [0, 0, 1.0]])
    H = np.linalg.inv(T) @ R @ P @ T
    # recorte: maior retângulo 3:4 centrado que cabe dentro da imagem transformada
    cs = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1.0]]).T
    q = H @ cs; q = (q[:2] / q[2]).T
    poly = q.astype(np.float32)
    cx, cy = poly[:, 0].mean(), poly[:, 1].mean()
    lo, hi = 0.5, 1.2
    for _ in range(30):
        s = (lo + hi) / 2; rw, rh = w * s / 2, h * s / 2
        pts = [(cx - rw, cy - rh), (cx + rw, cy - rh), (cx + rw, cy + rh), (cx - rw, cy + rh)]
        ok = all(cv2.pointPolygonTest(poly.reshape(-1, 1, 2), (float(x), float(y)), False) >= 0 for x, y in pts)
        lo, hi = (s, hi) if ok else (lo, s)
    s = lo; rw, rh = w * s / 2, h * s / 2
    # leva o retângulo de volta ao tamanho original (w x h)
    S = np.array([[w / (2 * rw), 0, 0], [0, h / (2 * rh), 0], [0, 0, 1.0]]) @ np.array([[1, 0, -(cx - rw)], [0, 1, -(cy - rh)], [0, 0, 1.0]])
    out = cv2.warpPerspective(img, S @ H, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    return out, (round(vx), round(vy), round(s, 3), len(segs))

def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def cor(img):
    f = img[..., ::-1].astype(np.float32) / 255.0  # RGB
    lum = f @ np.array([.2126, .7152, .0722], np.float32)
    # branco de referência: o que é claro e quase sem cor (teto, mesa, armário)
    mx, mn = f.max(-1), f.min(-1)
    m = (lum > .62) & (lum < .97) & ((mx - mn) < .12)
    if m.sum() > 2000:
        ref = f[m].mean(0); ganho = ref.mean() / ref
        ganho = 1 + (ganho - 1) * .7  # tira 70% do tom azulado/amarelado do LED
        f = f * ganho
    # um toque quente nos meios-tons e sombras (aconchego), brancos continuam brancos
    w = (1 - ss(.7, .95, lum))[..., None]
    f = f * (1 + w * np.array([.025, .006, -.03], np.float32))
    f = np.clip(f, 0, 1)
    # luz: abre sombras, segura os claros (curva suave)
    f = np.clip(f, 0, 1) ** 0.9
    f = np.clip((f - .5) * 1.07 + .5 + .015, 0, 1)
    rgb = (f * 255 + .5).astype(np.uint8)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    s = hsv[..., 1] / 255.0
    k = ss(.06, .22, s) * (1 - .6 * s)
    hsv[..., 1] = np.clip(s * (1 + .36 * k), 0, 1) * 255
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    return rgb[..., ::-1]

def detalhe(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[..., 0]
    cl = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8)).apply(L)
    L2 = cv2.addWeighted(L, .6, cl, .4, 0)  # contraste local leve ("clareza")
    blur = cv2.GaussianBlur(L2, (0, 0), 1.6)
    L3 = cv2.addWeighted(L2, 1.55, blur, -.55, 0)  # nitidez só na luz (sem halo colorido)
    lab[..., 0] = L3
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

def tratar(src, dst, endireitar=True):
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    img = cv2.fastNlMeansDenoisingColored(img, None, 3, 3, 7, 21)
    info = None
    if endireitar: img, info = endireita(img)
    img = cor(img)
    img = detalhe(img)
    cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, 93, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])
    return info

if __name__ == '__main__':
    import glob, os
    src_dir, dst_dir = sys.argv[1], sys.argv[2]
    # uso: python3 tratar-fotos.py <pasta com as fotos originais> <pasta de saída>  (precisa: pip install opencv-python-headless)
    for f in sorted(glob.glob(os.path.join(src_dir, 'sala-[0-9][0-9][0-9][0-9].*'))):
        n = os.path.splitext(os.path.basename(f))[0]
        print(n, tratar(f, os.path.join(dst_dir, n + '.jpg')))
