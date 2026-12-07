import io
import re
import requests
from urllib.parse import unquote
import cairosvg
from PIL import Image, ImageOps

DOC_URL = "https://yandex.ru/dev/weather/doc/ru/concepts/icons.md"

def get_icon_urls(doc_url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    response = requests.get(doc_url, headers=headers, timeout=15)
    response.raise_for_status()

    pattern = r'https://[^\s]+flat[^\s]+\.svg'
    urls = sorted(set(re.findall(pattern, response.text)))
    return urls

def convert_icons(url, size=(40, 40), threshold=128, path='../icons/weather'):
    raw_name = url.split("/")[-1].replace(".svg", "")
    icon_name = unquote(raw_name)
    filename = f"{path}/{icon_name}.png"

    response = requests.get(url, timeout=15)

    png_bytes = cairosvg.svg2png(
        bytestring=response.content,
        output_width=size[0],
        output_height=size[1]
    )

    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")

    alpha = img.getchannel("A")
    hard_alpha = alpha.point(lambda a: 255 if a > threshold else 0)

    icon = Image.new("RGBA", img.size, (0, 0, 0, 255))
    icon.putalpha(hard_alpha)
    icon.save(filename, format="PNG")

    print(f"Готово: {filename}")

if __name__ == "__main__":
    urls = get_icon_urls(DOC_URL)
    print(f"Найдено иконок: {len(urls)}")

    for url in urls:
        print(url)
        convert_icons(url, size=(40, 40), path='../icons/weather')
        convert_icons(url, size=(64, 64), path='../icons_7in5/weather')