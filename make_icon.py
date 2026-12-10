# -*- coding: utf-8 -*-
"""Generate the application icon used by both the EXE and the GUI window."""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.ico")

S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Deep blue rounded tile
d.rounded_rectangle((10, 10, 246, 246), radius=52, fill=(26, 82, 158, 255))
# Inner highlight ring (Spotlight focus)
d.ellipse((26, 26, 230, 230), outline=(255, 255, 255, 70), width=6)
d.ellipse((34, 34, 222, 222), outline=(255, 255, 255, 40), width=2)

# Photo frame
d.rounded_rectangle((58, 68, 198, 188), radius=12,
                    fill=(250, 252, 255, 255), outline=(180, 210, 245, 255), width=3)
# Sun
d.ellipse((142, 88, 170, 116), fill=(255, 190, 72, 255))
# Mountains
d.polygon([(62, 180), (106, 116), (140, 158), (162, 132), (194, 180)],
          fill=(52, 140, 96, 255))
# Snow cap
d.polygon([(106, 116), (95, 133), (106, 129), (117, 136)],
          fill=(238, 248, 255, 255))
# Frame base line
d.line((72, 180, 184, 180), fill=(26, 82, 158, 255), width=3)

img.save(OUT, format="ICO",
         sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                (64, 64), (128, 128), (256, 256)])
print("WROTE", OUT, os.path.getsize(OUT), "bytes")
