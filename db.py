import sqlite3
from typing import List, Optional

from models import Registro

DB_NAME = "dados_qr.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS registros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_id TEXT NOT NULL UNIQUE,
                data TEXT NOT NULL,
                cliente_obra TEXT NOT NULL,
                produto TEXT NOT NULL,
                projetista TEXT NOT NULL,
                qr_path TEXT
            )
        """)
        conn.commit()


def inserir_registro(registro: Registro) -> int:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO registros (
                codigo_id, data, cliente_obra, produto, projetista, qr_path
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            registro.codigo_id,
            registro.data,
            registro.cliente_obra,
            registro.produto,
            registro.projetista,
            registro.qr_path
        ))
        conn.commit()
        return cur.lastrowid


def atualizar_registro(registro: Registro) -> None:
    if registro.id is None:
        raise ValueError("Registro sem ID para atualização.")

    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""
            UPDATE registros
               SET data = ?,
                   cliente_obra = ?,
                   produto = ?,
                   projetista = ?,
                   qr_path = ?
             WHERE id = ?
        """, (
            registro.data,
            registro.cliente_obra,
            registro.produto,
            registro.projetista,
            registro.qr_path,
            registro.id
        ))
        conn.commit()


def excluir_registro(registro_id: int) -> None:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM registros WHERE id = ?", (registro_id,))
        conn.commit()


def buscar_por_id(registro_id: int) -> Optional[Registro]:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM registros WHERE id = ?", (registro_id,))
        row = cur.fetchone()
        if not row:
            return None

        return Registro(
            id=row["id"],
            codigo_id=row["codigo_id"],
            data=row["data"],
            cliente_obra=row["cliente_obra"],
            produto=row["produto"],
            projetista=row["projetista"],
            qr_path=row["qr_path"] or ""
        )


def listar_registros(filtro: str = "") -> List[Registro]:
    with get_conn() as conn:
        cur = conn.cursor()

        if filtro.strip():
            termo = f"%{filtro.strip()}%"
            cur.execute("""
                SELECT *
                  FROM registros
                 WHERE codigo_id LIKE ?
                    OR data LIKE ?
                    OR cliente_obra LIKE ?
                    OR produto LIKE ?
                    OR projetista LIKE ?
                 ORDER BY id DESC
            """, (termo, termo, termo, termo, termo))
        else:
            cur.execute("""
                SELECT *
                  FROM registros
                 ORDER BY id DESC
            """)

        rows = cur.fetchall()

        return [
            Registro(
                id=row["id"],
                codigo_id=row["codigo_id"],
                data=row["data"],
                cliente_obra=row["cliente_obra"],
                produto=row["produto"],
                projetista=row["projetista"],
                qr_path=row["qr_path"] or ""
            )
            for row in rows
        ]


def codigo_id_existe(codigo_id: str) -> bool:
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM registros WHERE codigo_id = ? LIMIT 1", (codigo_id,))
        return cur.fetchone() is not None