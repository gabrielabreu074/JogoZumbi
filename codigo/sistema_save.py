"""Salvamento em 3 slots usando SQLite, sem instalar bibliotecas extras."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path


class SistemaSave:
    def __init__(self, pasta_jogo):
        pasta = Path(pasta_jogo) / "saves"
        pasta.mkdir(exist_ok=True)
        self.banco = pasta / "partidas.db"
        with sqlite3.connect(self.banco) as conexao:
            conexao.execute("""
                CREATE TABLE IF NOT EXISTS partidas (
                    slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 1 AND 3),
                    dados TEXT NOT NULL,
                    salvo_em TEXT NOT NULL
                )
            """)

    @staticmethod
    def validar_slot(slot):
        if type(slot) is not int or not 1 <= slot <= 3:
            raise ValueError("O slot precisa ser 1, 2 ou 3")

    def salvar(self, slot, dados):
        self.validar_slot(slot)
        texto = json.dumps(dados, ensure_ascii=False)
        data = datetime.now().strftime("%d/%m/%Y %H:%M")
        with sqlite3.connect(self.banco) as conexao:
            conexao.execute("""
                INSERT INTO partidas (slot, dados, salvo_em)
                VALUES (?, ?, ?)
                ON CONFLICT(slot) DO UPDATE SET
                    dados=excluded.dados,
                    salvo_em=excluded.salvo_em
            """, (slot, texto, data))
        return data

    def carregar(self, slot):
        self.validar_slot(slot)
        with sqlite3.connect(self.banco) as conexao:
            linha = conexao.execute(
                "SELECT dados FROM partidas WHERE slot=?", (slot,)
            ).fetchone()
        return json.loads(linha[0]) if linha else None

    def excluir(self, slot):
        """Remove exclusivamente o save escolhido (1, 2 ou 3)."""
        self.validar_slot(slot)
        with sqlite3.connect(self.banco) as conexao:
            cursor = conexao.execute(
                "DELETE FROM partidas WHERE slot = ?", (slot,)
            )
            return cursor.rowcount > 0

    def listar(self):
        with sqlite3.connect(self.banco) as conexao:
            linhas = conexao.execute(
                "SELECT slot, salvo_em FROM partidas ORDER BY slot"
            ).fetchall()
        return dict(linhas)
