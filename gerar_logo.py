"""
Gera logo_texto.png com a fonte Fredoka One (Google Fonts).
Execute uma vez: python gerar_logo.py
"""
import urllib.request, os, sys

def main():
    font_path = os.path.join(os.path.dirname(__file__), "FredokaOne.ttf")

    # Baixa a fonte Fredoka One se ainda nao existir
    if not os.path.exists(font_path):
        print("Baixando fonte Fredoka One...")
        font_url = (
            "https://fonts.gstatic.com/s/fredokaone/v14/"
            "k3kUo8kEI-tA1RRcTZGmTmHBAQ.woff2"
        )
        # Tenta baixar como TTF via rawcdn / outro mirror
        ttf_url = "https://github.com/google/fonts/raw/main/ofl/fredokaone/FredokaOne-Regular.ttf"
        try:
            req = urllib.request.Request(ttf_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                with open(font_path, "wb") as f:
                    f.write(r.read())
            print("Fonte baixada com sucesso!")
        except Exception as e:
            print(f"Erro ao baixar fonte: {e}")
            sys.exit(1)

    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("Instalando Pillow...")
        import subprocess
        subprocess.run([sys.executable, "-m", "pip", "install", "Pillow", "-q"])
        from PIL import Image, ImageDraw, ImageFont

    # Renderiza RENALOAD em branco sobre fundo transparente
    font_size = 80
    font = ImageFont.truetype(font_path, font_size)

    # Mede o tamanho exato do texto
    dummy = Image.new("RGBA", (1, 1))
    draw  = ImageDraw.Draw(dummy)
    bbox  = draw.textbbox((0, 0), "RENALOAD", font=font)
    w = bbox[2] - bbox[0] + 24
    h = bbox[3] - bbox[1] + 16

    img  = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text((12, 8), "RENALOAD", font=font, fill=(255, 255, 255, 255))

    out = os.path.join(os.path.dirname(__file__), "logo_texto.png")
    img.save(out)
    print(f"Logo gerado: {out}  ({w}x{h}px)")
    print("Pronto! Abra o app normalmente.")

if __name__ == "__main__":
    main()
