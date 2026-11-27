"""Registre armas novas AQUI para serem encontradas no saque e nos saves.

Os tipos de munição são nomes internos do JOGO, não descrições reais.
A imagem deve existir em imagens/armas/.
"""
from pathlib import Path

ARMAS = {
    'Pistola': {
        'imagem': 'pistola.png',
        'capacidade': 12,
        'municao_inicial': 12,
        'reserva_inicial': 36,
        'tipo_municao': 'leve',
        'peso_loot': 4,
        'municao_loot': (8, 18),
        'automatico': False,
        'intervalo_disparo_ms': 230,
        'tempo_recarga_ms': 850,
        'dano': 25,
        'velocidade_projetil': 12,
        'alcance': 760,
    },
    'Fuzil': {
        'imagem': 'fuzil.png',
        'capacidade': 30,
        'municao_inicial': 30,
        'reserva_inicial': 60,
        'tipo_municao': 'fuzil',
        'peso_loot': 1,
        'municao_loot': (12, 30),
        'automatico': True,
        'intervalo_disparo_ms': 135,
        'tempo_recarga_ms': 1250,
        'dano': 34,
        'velocidade_projetil': 16,
        'alcance': 880,
    },
    'Submetralhadora': {
        'imagem': 'submetralhadora.png',
        'capacidade': 30,
        'municao_inicial': 30,
        'reserva_inicial': 60,
        'tipo_municao': 'leve',
        'peso_loot': 2,
        'municao_loot': (8, 18),
        'automatico': True,
        'intervalo_disparo_ms': 100,
        'tempo_recarga_ms': 850,
        'dano': 20,
        'velocidade_projetil': 20,
        'alcance': 700,

    },
    'Doze': {
        'imagem': 'doze.png',
        'capacidade': 6,
        'municao_inicial': 6,
        'reserva_inicial': 24,
        'tipo_municao': 'cartucho',
        'peso_loot': 1,
        'municao_loot': (4, 10),
        'automatico': False,
        'intervalo_disparo_ms': 800,
        'tempo_recarga_ms': 1500,
        'dano': 125,
        'velocidade_projetil': 12,
        'alcance': 350,
    },

}


def dados_arma(nome):
    if nome not in ARMAS:
        raise ValueError(f'Cadastre a arma {nome!r} em codigo/catalogo_armas.py')
    return ARMAS[nome]


def criar_arma(nome, x, y, *, capacidade=None, municao=None, reserva=None):
    """Usado para gerar armas do chão, das caixas e dos slots de save."""
    from codigo.arma import Arma

    info = dados_arma(nome)
    caminho = Path(__file__).resolve().parent.parent / 'imagens' / 'armas' / info['imagem']
    if not caminho.is_file():
        raise FileNotFoundError(f'Imagem da arma não encontrada: {caminho}')
    arma = Arma(
        nome, str(caminho), x, y,
        capacidade=info['capacidade'] if capacidade is None else capacidade,
        municao=info['municao_inicial'] if municao is None else municao,
        reserva=info['reserva_inicial'] if reserva is None else reserva,
    )
    arma.automatico = info.get('automatico', False)
    arma.intervalo_disparo_ms = info.get('intervalo_disparo_ms', 320)
    arma.tempo_recarga_ms = info.get('tempo_recarga_ms', 1000)
    arma.dano = info.get('dano', 25)
    arma.velocidade_projetil = info.get('velocidade_projetil', 12)
    arma.alcance = info.get('alcance', 750)
    return arma


def tipo_municao(nome):
    return dados_arma(nome)['tipo_municao']
