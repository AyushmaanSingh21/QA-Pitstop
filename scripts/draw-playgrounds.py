"""Build original 16 px surface tiles and transparent workshop prop atlases."""

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFont


OUTPUT = Path(__file__).resolve().parents[1] / "public" / "art" / "floors"
OUTPUT.mkdir(exist_ok=True)


def surfaces(pit):
    tiles = Image.new("RGBA", (16 * 16, 16))
    rng = Random(31)
    for i in range(16):
        tile = Image.new("RGBA", (16, 16))
        d = ImageDraw.Draw(tile)
        if i < 5:
            shades = ["#566476", "#556374", "#566574", "#596777", "#697988"] if pit else [
                "#796d5b", "#786c5a", "#796e5d", "#7c705e", "#998b71"]
            d.rectangle((0, 0, 15, 15), fill=shades[i])
            for _ in range(8):
                x, y = rng.randrange(16), rng.randrange(16)
                d.line((x, y, x + rng.randrange(2), y), fill=("#606e7e" if pit else "#817664"))
        elif i == 5:  # Wall courses
            d.rectangle((0, 0, 15, 15), fill="#303b48" if pit else "#563c31")
            for y in (0, 5, 10, 15):
                for x in range(-8 if y % 2 else 0, 16, 8):
                    d.rectangle((x, y, x+6, y+3), fill=rng.choice(
                        ["#454f60", "#424e5c"] if pit else ["#946045", "#83563e", "#98684f"]))
                    d.line((x, y, x+5, y), fill="#556273" if pit else "#a67351")
        elif i == 6:  # Wall footing and shadow
            d.rectangle((0, 0, 15, 15), fill="#303a42" if pit else "#463f34")
            for y, c in [(1,"#888174"), (5,"#262d2d"), (7,"#65615a"), (12,"#393b39")]:
                d.line((0,y,15,y), fill=c)
        elif i == 7:  # Entry lane
            d.rectangle((0,0,15,15),fill="#30363f" if pit else "#414442")
            for _ in range(15):
                d.point((rng.randrange(16),rng.randrange(16)),fill="#414751")
        elif i == 8:  # Safety stripes
            d.rectangle((0,0,15,15),fill="#34393b")
            for x in (-16,0,16):
                d.polygon([(x,15),(x+6,15),(x+21,0),(x+15,0)],fill="#eca548" if pit else "#d4ac63")
        elif i == 9:
            d.rectangle((0,0,15,15),fill="#272f33")
            for x in range(1,16,4):
                d.rectangle((x,2,x+1,13),fill="#59605b")
        elif i in (10,11,12,13):
            box=[(0,0,15,1),(14,0,15,15),(0,14,15,15),(0,0,1,15)][i-10]
            d.rectangle(box,fill="#f7dec2" if pit else "#e1bf73")
        elif i == 14:
            for x in range(0,16,8):
                d.rectangle((x,7,x+4,8),fill="#eae7cc")
        else:
            for y in (0,8):
                for x in (0,8):
                    d.rectangle((x,y,x+7,y+7),fill="#ece9d6" if x==y else "#273442")
        tiles.paste(tile,(16*i,0))
    return tiles


def fixtures(pit):
    # Cells, left to right: bench, Chief's desk, rack, sign, doorway, window, trolley, light.
    atlas = Image.new("RGBA", (96*4, 48*2))
    ink, wood, metal = "#22282a", "#956845", "#566e72"
    accent = "#e75f38" if pit else "#548780"
    glint = "#a8d5e2" if pit else "#ffe4a4"
    font = ImageFont.load_default(size=10)
    for i in range(8):
        asset = Image.new("RGBA",(96,48))
        d = ImageDraw.Draw(asset)
        box, line = d.rectangle, d.line
        def panel(bounds, face, rim=ink):
            box(bounds, fill=face, outline=rim)
        def screen(x,y,w,h):
            panel((x,y,x+w,y+h),"#60717c")
            box((x+2,y+2,x+w-2,y+h-2),fill="#193540")
            line([(x+3,y+h-5),(x+6,y+h-6),(x+8,y+4),(x+11,y+h-5),(x+w-3,y+5)],fill="#8ed6cd")
            box((x+w//2-1,y+h+1,x+w//2+1,y+h+4),fill=ink)
        if i in (0,1):
            panel((3,26,92,44), metal if pit else wood)
            box((5,43,89,46),fill=ink)
            for x in (6,35,64):
                panel((x,29,x+24,41),accent)
                for y in (32,37):
                    line((x+2,y+2,x+22,y+2),fill="#394d4d")
                    line((x+8,y,x+17,y),fill="#d1c7ae")
            panel((1,22,94,28),"#c6beab" if pit else "#c69760")
            line((3,23,92,23),fill=glint)
            if i == 0 and not pit:
                panel((7,1,85,21),"#ad8458")
                for y in range(4,20,4):
                    for x in range(10,84,4): d.point((x,y),fill="#6c533e")
                for j,x in enumerate((15,24,33,42,51,60)):
                    y=6+j%3
                    line((x,y,x,16+(j%2)),fill="#c7c5ab",width=2)
                    line((x-2,y-2,x+1,y+1,x+3,y-2),fill="#e2dfc4")
                box((68,16,81,21),fill="#934c3a")
            elif i == 0 or pit:
                for x in (6,33,60): screen(x,3,24,15)
            else:
                screen(10,3,30,15)
                panel((46,19,60,23),"#efdbb1")
                panel((74,10,85,21),"#aa6952")
                line((78,10,80,4),fill="#ddd2b8")
            line((5,26,91,26),fill="#736e60")
        elif i == 2:
            for x in (4,88): panel((x,2,x+3,46),metal)
            for row in (2,23):
                for j,x in enumerate((11,24,39,54,69)):
                    if pit:
                        d.rounded_rectangle((x,row+2,x+10,row+17),radius=3,fill=ink)
                        for k in (2,4,8): line((x+k,row+4,x+k,row+15),fill="#495463")
                        line((x+1,row+7,x+9,row+7),fill="#d2a958")
                    else:
                        col=["#a6543c","#678783","#c6a366","#9b9b77","#62818a"][j]
                        panel((x,row+5-j%3,x+10,row+16),col)
                        box((x+2,row+2-j%3,x+7,row+4-j%3),fill="#343c39")
                        line((x+2,row+10,x+8,row+10),fill="#eee1b3",width=2)
                panel((3,row+18,92,row+21),wood if not pit else metal)
        elif i == 3:
            panel((4,7,91,38),ink)
            panel((5,5,90,35),accent)
            d.rectangle((8,8,87,32),outline="#e8d8a5")
            d.text((48,20),"PIT  /  01" if pit else "MOTOR WORKS",font=font,anchor="mm",fill="#fff2d4",stroke_width=0)
            for x in (8,86):
                for y in (8,32): d.point((x,y),fill=ink)
        elif i == 4:
            for x in (0,87):
                panel((x,1,x+8,46),metal if pit else wood)
                line((x+2,3,x+2,44),fill=glint)
            panel((0,1,95,8),metal)
            for x in range(7,90,8): line((x,3,x+3,6),fill=glint)
        elif i == 5:
            panel((3,5,92,36),"#353e3f")
            for x in (6,27,48,69):
                panel((x,8,x+19,31),"#76999e" if pit else "#cfb887")
                d.polygon([(x+2,10),(x+12,10),(x+2,21)],fill="#aec4c0" if pit else "#f5dc9f")
                line((x,21,x+18,21),fill=ink)
            panel((1,35,94,39),metal if pit else wood)
        elif i == 6:
            panel((26,12,68,39),accent)
            panel((23,9,70,15),"#bfc4b5")
            for y in (19,25,31):
                line((29,y+3,65,y+3),fill=ink); line((40,y,54,y),fill=glint)
            for x in (28,59): d.ellipse((x,39,x+6,45),fill=ink)
            panel((32,5,43,10),"#d59a54")
        else:
            panel((6,19,89,26),metal)
            box((10,22,85,24),fill=glint)
            for x in (11,81): line((x,5,x,18),fill=ink,width=2)
        atlas.paste(asset,((i%4)*96,(i//4)*48))
    return atlas


def race_car():
    car=Image.new("RGBA",(56,92))
    d=ImageDraw.Draw(car)
    for y in (16,64):
        d.line((7,y+6,49,y+6),fill="#737e87",width=3)
        for x in (2,44):
            d.rounded_rectangle((x,y,x+9,y+15),radius=2,fill="#182129",outline="#10161c")
            d.line((x+2,y+2,x+2,y+12),fill="#535f69")
    def shell(points, fill): d.polygon(points,fill=fill,outline="#202a32")
    shell([(5,6),(50,6),(52,13),(34,14),(29,22),(22,14),(4,13)],"#df643e")
    shell([(26,5),(30,5),(33,31),(40,39),(42,55),(35,71),(34,80),(21,80),(20,69),(13,55),(16,38),(23,31)],"#ed7540")
    d.polygon([(27,8),(29,8),(30,29),(27,37),(25,28)],fill="#f5daa3")
    shell([(23,40),(27,34),(32,39),(33,50),(28,55),(22,49)],"#28444c")
    d.ellipse((25,41,30,47),fill="#b6d9d4")
    d.line((19,53,23,65,27,75),fill="#f0b079",width=2)
    d.line((37,52,32,68),fill="#874246",width=2)
    shell([(8,78),(46,78),(47,86),(8,86)],"#2e4a54")
    d.line((10,80,44,80),fill="#efe3c3",width=2)
    return car


if __name__ == "__main__":
    for theme in ("old-garage","pit-lane"):
        surfaces(theme=="pit-lane").save(OUTPUT/f"{theme}-tiles.png")
        fixtures(theme=="pit-lane").save(OUTPUT/f"{theme}-props.png")
    race_car().save(OUTPUT/"single-seater.png")
