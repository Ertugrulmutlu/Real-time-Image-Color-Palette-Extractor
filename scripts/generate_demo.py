"""Generate a reproducible synthetic input and its extracted palette (no network)."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core.extractor import kmeans_colors
from core.color_ops import rgb_to_hex, ideal_text_color


def main():
    out=ROOT/'docs/assets'; out.mkdir(parents=True,exist_ok=True)
    rgb=[(26,42,66),(45,128,139),(231,178,101),(218,105,90),(240,233,218)]
    arr=np.zeros((400,1000,3),dtype=np.uint8)
    for i,(left,right) in enumerate([(0,350),(350,600),(600,780),(780,900),(900,1000)]):
        arr[:,left:right]=rgb[i]
    image=Image.fromarray(arr); image.save(out/'demo-input.png')
    centers,weights=kmeans_colors(image,k=5)
    canvas=Image.new('RGB',(1080,490),'#f4f6fa'); d=ImageDraw.Draw(canvas)
    try:
        f=ImageFont.truetype('DejaVuSans.ttf',24); big=ImageFont.truetype('DejaVuSans-Bold.ttf',31); small=ImageFont.truetype('DejaVuSans.ttf',19)
    except OSError:
        f=big=small=ImageFont.load_default()
    d.text((40,27),'From pixels to a reusable color palette',font=big,fill='#18253a')
    d.text((40,76),'Synthetic input  /  5 RGB clusters  /  actual extraction output',font=small,fill='#49576c')
    canvas.paste(image.resize((1000,180)),(40,114))
    for i,(c,w) in enumerate(zip(centers,weights)):
        color=tuple(map(int,c)); x=40+i*200
        d.rectangle((x,319,x+188,410),fill=color)
        d.text((x+12,337),rgb_to_hex(color).upper(),font=f,fill=ideal_text_color(color))
        d.text((x+12,376),f'{w:.0%}',font=small,fill=ideal_text_color(color))
    d.text((40,446),'Cluster share = fraction of resized image pixels assigned to each centroid.',font=small,fill='#49576c')
    canvas.save(out/'palette-demo.png')
    print(list(zip([rgb_to_hex(tuple(map(int,c))) for c in centers],weights.tolist())))

if __name__=='__main__': main()
