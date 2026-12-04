"""Create Windows and web icon assets from the HallMeter SVG geometry."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from version import VERSION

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


# Branded Windows installer images. Use Segoe UI on the Windows builder,
# with Pillow's default font as a fallback for other platforms.
def font(size, bold=False):
    for name in (("segoeuib.ttf","arialbd.ttf") if bold else ("segoeui.ttf","arial.ttf")):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

panel=Image.new("RGB",(164,314),"#0d1520")
pd=ImageDraw.Draw(panel)
for y in range(314):
    color=(13+int(10*y/314),21+int(18*y/314),32+int(27*y/314))
    pd.line((0,y,164,y),fill=color)
pd.rounded_rectangle((14,18,150,296),radius=15,outline="#30475d",width=1)
mark=im.resize((96,96),Image.Resampling.LANCZOS)
panel.paste(mark,(34,52),mark)
pd.text((82,164),"HallMeter",font=font(21,True),fill="#f0f7ff",anchor="mm")
pd.text((82,190),"SOUND MONITOR",font=font(10),fill="#9fb4c9",anchor="mm")
pd.line((32,222,132,222),fill="#3b556d",width=1)
for x,col in ((51,"#eab308"),(81,"#22c55e"),(111,"#ef4444")):
    pd.ellipse((x-5,240,x+5,250),fill=col)
pd.text((82,276),"v"+VERSION,font=font(11),fill="#9fb4c9",anchor="mm")
panel.save(folder/"wizard.bmp")
small=Image.new("RGB",(58,58),"#152334")
mark=im.resize((56,56),Image.Resampling.LANCZOS)
small.paste(mark,(1,1),mark)
small.save(folder/"wizard-small.bmp")

# Embed the product name and version in Windows Explorer file properties.
version_tuple=tuple(int(x) for x in VERSION.split("."))+(0,)
resource=f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={version_tuple!r}, prodvers={version_tuple!r},
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904b0',[
    StringStruct('CompanyName','HallMeter'),
    StringStruct('FileDescription','HallMeter sound level monitor'),
    StringStruct('FileVersion','{VERSION}'),
    StringStruct('InternalName','HallMeter'),
    StringStruct('OriginalFilename','HallMeter.exe'),
    StringStruct('ProductName','HallMeter'),
    StringStruct('ProductVersion','{VERSION}')
  ])]), VarFileInfo([VarStruct('Translation',[1033,1200])])])
"""
(folder/"version-info.txt").write_text(resource,encoding="utf-8")
