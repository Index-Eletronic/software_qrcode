from dataclasses import dataclass
from typing import Optional


@dataclass
class Registro:
    id: Optional[int]
    codigo_id: str
    data: str
    cliente_obra: str
    produto: str
    projetista: str
    qr_path: str = ""