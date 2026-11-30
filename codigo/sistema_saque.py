"""Tabela de saque extensível: sem dependência do Pygame.

'item' pode ser municao, kit_medico, arma ou vazio. Cada caixa só sorteia
uma vez; o mapa persiste a chave de saque nos flags dos slots de save.
"""
import random

from codigo.catalogo_armas import ARMAS

# Objetos que já existem nas texturas dos interiores TMX.
# Pode colocar mais tiles aqui sem editar nenhum dos 31 mapas.
OBJETOS_SAQUE = {
    'caixa': 'Caixa',
    'armario': 'Armário',
    'estante': 'Estante',
    'escrivaninha': 'Escrivaninha',
    'cofre': 'Cofre',
    'prateleira_comida': 'Prateleira',
    'arquivo': 'Arquivo',
    'mesa': 'Mesa',
    'lixo': 'Lixeira',
}


def sortear_saque(objeto, predio='', armas_possuidas=(), sorteador=None):
    """Escolhe item virtual. Novas armas do catálogo entram automaticamente.

    O conteúdo é definido somente na abertura, e o objeto deixa de dar
    recompensas após a primeira busca. A chance muda conforme o móvel.
    """
    rng = sorteador or random
    origem = (predio or '').lower()
    # Hospitais/farmácias são ótimos para kits; delegacias/arsenais para munição.
    if any(p in origem for p in ('hospital', 'farmacia', 'posto')):
        pesos = (28, 62, 3, 7)  # municao, kit, arma, vazio
    elif any(p in origem for p in ('delegacia', 'base_militar', 'bunker')):
        pesos = (65, 20, 10, 5)
    elif objeto == 'cofre':
        pesos = (46, 22, 26, 6)
    elif objeto in ('caixa', 'armario'):
        pesos = (48, 37, 8, 7)
    else:
        pesos = (42, 43, 4, 11)
    tipo = rng.choices(['municao', 'kit_medico', 'arma', 'vazio'], weights=pesos, k=1)[0]

    if tipo == 'kit_medico':
        return {'tipo': 'kit_medico', 'quantidade': 1}
    if tipo == 'vazio':
        return {'tipo': 'vazio'}
    if tipo == 'arma':
        disponiveis = [(nome, info) for nome, info in ARMAS.items()
                       if info.get('peso_loot', 0) > 0 and nome not in armas_possuidas]
        if disponiveis:
            nomes = [nome for nome, _ in disponiveis]
            pesos_arma = [info['peso_loot'] for _, info in disponiveis]
            return {'tipo': 'arma', 'nome': rng.choices(nomes, weights=pesos_arma, k=1)[0]}
        # Todas as armas já foram encontradas: dar algo útil no lugar.
        tipo = 'municao'
    if tipo == 'municao':
        opcoes = [(nome, cfg) for nome, cfg in ARMAS.items()
                  if cfg.get('peso_loot', 0) > 0]
        if not opcoes:
            return {'tipo': 'kit_medico', 'quantidade': 1}
        nome = rng.choices([n for n, _ in opcoes],
                          weights=[c['peso_loot'] for _, c in opcoes], k=1)[0]
        cfg = ARMAS[nome]
        minimo, maximo = cfg['municao_loot']
        return {'tipo': 'municao', 'tipo_municao': cfg['tipo_municao'],
                'quantidade': rng.randint(minimo, maximo)}
    return {'tipo': 'vazio'}
