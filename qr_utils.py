import random
from pathlib import Path

import qrcode

from db import codigo_id_existe

PASTA_QR = Path("qrcodes")
PASTA_QR.mkdir(exist_ok=True)


def gerar_codigo_id_unico() -> str:
    while True:
        codigo = str(random.randint(10000000, 99999999))
        if not codigo_id_existe(codigo):
            return codigo


def montar_texto_qr(
    codigo_id: str,
    data: str,
    cliente_obra: str,
    produto: str,
    projetista: str
) -> str:
    return (
        f"ID={codigo_id}\n"
        f"Data={data}\n"
        f"Cliente={cliente_obra}\n"
        f"Produto={produto}\n"
        f"Projetista={projetista}"
    )


def gerar_qrcode_arquivo(
    codigo_id: str,
    data: str,
    cliente_obra: str,
    produto: str,
    projetista: str
) -> str:
    conteudo = montar_texto_qr(
        codigo_id=codigo_id,
        data=data,
        cliente_obra=cliente_obra,
        produto=produto,
        projetista=projetista
    )

    caminho = PASTA_QR / f"{codigo_id}.png"

    qr = qrcode.QRCode(
        version=2,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=12,
        border=4
    )
    qr.add_data(conteudo)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(caminho)

    return str(caminho)