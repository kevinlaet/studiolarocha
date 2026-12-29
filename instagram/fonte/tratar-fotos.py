# Tratamento das fotos da sala: cores mais vivas (piso, madeira, poltronas e parede), um toque mais quente,
# brancos continuam brancos, contraste e nitidez leves. Não muda nada do ambiente.
import sys, numpy as np
from PIL import Image, ImageFilter
def ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def tratar(src, dst):
    a = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255.0
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    # esquenta só sombras e meios-tons (teto, mesa e porta branca não ficam amarelados)
    w = (1 - ss(.7, .95, lum))[..., None]
    a = a * (1 + w * np.array([.035, .008, -.04], np.float32))
    # curva em S suave + um pouco mais de luz
    a = np.clip(a, 0, 1)
    a = np.clip((a - .5) * 1.09 + .5 + .025, 0, 1)
    im = Image.fromarray((a * 255 + .5).astype(np.uint8))
    h, s, v = [np.asarray(c).astype(np.float32) / 255.0 for c in im.convert('HSV').split()]
    # saturação: aviva o que tem cor; quase-branco e cinza ficam neutros; o que já é muito forte sobe pouco
    k = ss(.06, .22, s) * (1 - .6 * s)
    s = np.clip(s * (1 + .42 * k), 0, 1)
    im = Image.fromarray((np.stack([h, s, v], -1) * 255 + .5).astype(np.uint8), 'HSV').convert('RGB')
    im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=55, threshold=3))
    im.save(dst, quality=86, optimize=True, progressive=True)
if __name__ == '__main__':
    import glob, os
    src_dir, dst_dir = sys.argv[1], sys.argv[2]
    for f in sorted(glob.glob(os.path.join(src_dir, 'sala-*.jpg'))):
        tratar(f, os.path.join(dst_dir, os.path.basename(f)))
