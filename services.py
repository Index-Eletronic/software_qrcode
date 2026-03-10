import os
from datetime import datetime
from typing import Optional

from db import (
    inserir_registro,
    atualizar_registro,
    excluir_registro,
    buscar_por_id,
)
from models import Registro
from qr_utils import gerar_codigo_id_unico, gerar_qrcode_arquivo


def criar_novo_registro_vazio() -> Registro:
    return Registro(
        id=None,
        codigo_id=gerar_codigo_id_unico(),
        data=datetime.now().strftime("%d/%m/%Y"),
        cliente_obra="",
        produto="",
        projetista="",
        qr_path=""
    )


def data_valida(data_texto: str) -> bool:
    try:
        datetime.strptime(data_texto, "%d/%m/%Y")
        return True
    except ValueError:
        return False


def validar_registro(
    data: str,
    cliente_obra: str,
    produto: str,
    projetista: str
) -> Optional[str]:
    data = data.strip()

    if not data:
        return "Informe a Data."

    if len(data) != 10:
        return "A Data deve estar no formato dd/mm/aaaa."

    if not data_valida(data):
        return "Data inválida. Informe uma data real no formato dd/mm/aaaa."

    if not cliente_obra.strip():
        return "Informe Cliente/Obra."

    if not produto.strip():
        return "Informe o Produto."

    if not projetista.strip():
        return "Informe o Projetista."

    return None


def salvar_registro(registro: Registro) -> Registro:
    qr_path = gerar_qrcode_arquivo(
        codigo_id=registro.codigo_id,
        data=registro.data,
        cliente_obra=registro.cliente_obra,
        produto=registro.produto,
        projetista=registro.projetista
    )
    registro.qr_path = qr_path

    if registro.id is None:
        novo_id = inserir_registro(registro)
        registro.id = novo_id
    else:
        atualizar_registro(registro)

    return registro


def regenerar_qr(registro: Registro) -> Registro:
    qr_path = gerar_qrcode_arquivo(
        codigo_id=registro.codigo_id,
        data=registro.data,
        cliente_obra=registro.cliente_obra,
        produto=registro.produto,
        projetista=registro.projetista
    )
    registro.qr_path = qr_path

    if registro.id is not None:
        atualizar_registro(registro)

    return registro


def remover_registro(registro_id: int) -> None:
    registro = buscar_por_id(registro_id)
    if registro and registro.qr_path and os.path.exists(registro.qr_path):
        try:
            os.remove(registro.qr_path)
        except OSError:
            pass

    excluir_registro(registro_id)