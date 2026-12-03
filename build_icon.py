"""Create Windows and web icon assets from the HallMeter SVG geometry."""
from pathlib import Path
from PIL import Image, ImageDraw

folder = Path(__file__).resolve().parent / "assets"
scale = 4
im = Image.new("RGBA", (128 * scale, 128 * scale))
draw = ImageDraw.Draw(im)
def rect(x, y, w, h, r, color):
    draw.rounded_rectangle((x*scale,y*scale,(x+w)*scale-1,(y+h)*scale-1),r*scale,fill=color)
rect(3,3,122,122,25,"#152334")
for x,y,h,color in [(18,53,22,"#94a3b8"),(38,44,40,"#eab308"),(58,29,70,"#22c55e"),(78,39,50,"#22c55e"),(98,49,30,"#ef4444")]:
    rect(x,y,13,h,5,color)
im.resize((180,180),Image.Resampling.LANCZOS).save(folder / "logo.png")
im.resize((256,256),Image.Resampling.LANCZOS).save(folder / "logo.ico", sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
