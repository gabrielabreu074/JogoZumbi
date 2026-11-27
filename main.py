import pygame
import random
import os
from pathlib import Path
import math
import sqlite3

# Os arquivos dos sprites são relativos à pasta do projeto.
os.chdir(Path(__file__).resolve().parent)

from codigo.mapa import Mapa
from codigo.personagem import Personagem
from codigo.camera import Camera
from codigo.zumbi import Zumbi
from codigo.hud import HUD
from codigo.item import Item
from codigo.fundo_menu import FundoMenu
from codigo.arma import Arma
from codigo.catalogo_armas import ARMAS, criar_arma, tipo_municao
from codigo.projetil import Projetil
from codigo.sistema_save import SistemaSave
from codigo.menu_pausa import MenuPausa, PreferenciasAudio
from codigo.sistema_noites import SistemaNoites
from codigo.minimapa import Minimapa


pygame.init()

if not pygame.mixer.get_init():
    pygame.mixer.init()

pygame.mixer.set_num_channels(16)
pygame.mixer.set_reserved(4)


# Sons
pasta_sons = Path(__file__).resolve().parent / "sons"

som_chuva = pygame.mixer.Sound(str(pasta_sons / "chuva.wav"))
som_vento = pygame.mixer.Sound(str(pasta_sons / "vento.wav"))
som_clique = pygame.mixer.Sound(str(pasta_sons / "click_no_botao.wav"))
som_transicao = pygame.mixer.Sound(str(pasta_sons / "transicao.wav"))
som_fuzil = pygame.mixer.Sound(str(pasta_sons / "efeito_fuzil_jogo.wav"))

som_chuva.set_volume(0.25)
som_vento.set_volume(0.15)
som_clique.set_volume(0.50)
som_transicao.set_volume(0.40)

canal_chuva = pygame.mixer.Channel(0)
canal_vento = pygame.mixer.Channel(1)
canal_clique = pygame.mixer.Channel(2)
canal_transicao = pygame.mixer.Channel(3)

saindo = False

def escolher_tipo_zumbi(noite):
    tipos = ["comum", "corredor", "tanque"]

    if noite <= 2:
        pesos = [85, 15, 0]
    elif noite <= 4:
        pesos = [65, 25, 10]
    else:
        pesos = [45, 35, 20]

    return random.choices(
        tipos, weights=pesos, k=1
    )[0]

# Configurações da janela
LARGURA = 1280
ALTURA = 720

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Jogo Zumbi")

fundo_menu = FundoMenu(LARGURA, ALTURA)
clock = pygame.time.Clock()
sistema_save = SistemaSave(Path(__file__).resolve().parent)
preferencias_audio = PreferenciasAudio(Path(__file__).resolve().parent)


def aplicar_volume():
    """Controla sons existentes sem perder a proporcao chuva/vento/efeitos."""
    volume = preferencias_audio.volume
    som_chuva.set_volume(0.25 * volume)
    som_vento.set_volume(0.15 * volume)
    som_clique.set_volume(0.50 * volume)
    som_transicao.set_volume(0.40 * volume)
    som_fuzil.set_volume(0.30 * volume)
    pygame.mixer.music.set_volume(volume)


aplicar_volume()


# Mundo grande: tiles de 256px nos arquivos TMX aparecem com 72px no jogo.
sistema_noites = SistemaNoites()
inter_spawn = sistema_noites.intervalo_spawn()
max_zumbis = sistema_noites.limite_zumbis()
ultimo_spawn = 0
zumbis_vivos = 0

CHANCE_BARULHO = {
    "Pistola": 0.05,
    "Fuzil": 0.08,
    "Submetralhadora": 0.12,
    "Doze": 0.16,
}

INTERVALO_BARULHO = 3000
ultimo_spawn_barulho = -INTERVALO_BARULHO

camera=Camera()
mapa=Mapa(tela,camera)
personagem=Personagem(tela,mapa)
personagem.retangulo.center=mapa.posicao_inicial

zumbis=[]
zumbis_exterior=[]
# Zumbis que seguirão o personagem pela porta: (instante_de_entrada, zumbi)
zumbis_pendentes=[]
# Mantém separadas as entidades deixadas em cada prédio durante a partida.
zumbis_interiores={}
interior_atual_id=None
projeteis=[]
camera.seguir(personagem)

# O minimapa usa uma imagem REAL gerada a partir dos chunks TMX.
minimapa = Minimapa(Path(__file__).resolve().parent / "imagens" / "mapa_geral.png")


def chave_interior_atual():
    """Identifica um prédio sem misturar casas que usam o mesmo arquivo TMX."""
    if not mapa.dentro:
        return None
    local = str(mapa.local_id or "").strip()
    if local:
        return (local, mapa.nome_interior)
    # TMX antigos podem não ter 'local': use a localização da porta exterior.
    x, y = mapa.posicao_exterior or mapa.posicao_inicial
    t = mapa.tamanho_tile
    return (mapa.nome_interior, x // t, y // t)


def atualizar_entrada_zumbis():
    """Transfere aos poucos os perseguidores para perto da entrada do interior.

    Cada zumbi só muda de coordenadas depois de encontrar um ponto livre;
    se todas as posições estiverem ocupadas, ele espera outra atualização.
    """
    if not mapa.dentro or not zumbis_pendentes:
        return
    if game_over or not personagem.vivo or sistema_noites.vitoria:
        return

    agora = pygame.time.get_ticks()
    # Usa a mesma região de entrada definida no mapa para o personagem.
    entrada_x, entrada_y = mapa.procurar_posicao_livre(7, 10)
    t = mapa.tamanho_tile

    for pendente in zumbis_pendentes[:]:
        horario, inimigo = pendente
        if not inimigo.vivo:
            zumbis_pendentes.remove(pendente)
            continue
        if agora < horario:
            continue

        # Posições mais próximas primeiro; não surgem dentro das paredes.
        for raio in (1, 2, 3, 4):
            posicoes = [
                (dx, dy)
                for dy in range(-raio, raio + 1)
                for dx in range(-raio, raio + 1)
                if max(abs(dx), abs(dy)) == raio
            ]
            # Em caso de empate, prefira locais abaixo da entrada.
            posicoes.sort(key=lambda par: (-par[1], abs(par[0])))

            encontrou = False
            for dx, dy in posicoes:
                candidato = inimigo.retangulo.copy()
                candidato.center = (entrada_x + dx * t, entrada_y + dy * t)
                if not mapa.pode_andar(candidato):
                    continue
                if candidato.colliderect(personagem.retangulo.inflate(60, 60)):
                    continue
                if any(outro.vivo and candidato.colliderect(outro.retangulo)
                       for outro in zumbis):
                    continue

                inimigo.retangulo.center = candidato.center
                # Recalcula a rota da IA no novo cenário.
                inimigo._rota = []
                inimigo._rota_destino = None
                inimigo._ultima_busca = 0
                inimigo.seguir(personagem)
                zumbis.append(inimigo)
                zumbis_pendentes.remove(pendente)
                encontrou = True
                break
            if encontrou:
                break

def criar_zumbi():
    """Tenta colocar zumbis em chão livre perto do personagem, fora da tela imediata."""
    px,py=personagem.retangulo.center
    for _ in range(65):
        angulo=random.uniform(0,math.tau)
        distancia=random.randint(370,650)
        x=int(px+math.cos(angulo)*distancia)
        y=int(py+math.sin(angulo)*distancia)
        area = pygame.Rect((0, 0), Zumbi.TAMANHO_COLISAO)
        area.center = (x, y)
        if mapa.pode_andar(area) and all(not area.colliderect(z.retangulo.inflate(8,8))
                                         for z in zumbis if z.vivo):
            tipo = escolher_tipo_zumbi(sistema_noites.numero_dificuldade)
            novo=Zumbi(tela,mapa,area.x,area.y,tipo=tipo)
            novo.seguir(personagem)
            sistema_noites.aplicar_status(novo)
            return novo
    return None

def tentar_spawn_por_barulho(arma, agora):
    global ultimo_spawn_barulho

    if mapa.dentro or game_over or sistema_noites.vitoria:
        return

    if agora - ultimo_spawn_barulho < INTERVALO_BARULHO:
        return

    chance = CHANCE_BARULHO.get(arma.nome, 0.05)

    if random.random() >=chance:
        return

    vivos = sum(1 for z in zumbis if z.vivo)

    if vivos >= sistema_noites.limite_zumbis():
        return

    novo = criar_zumbi()

    if novo is not None:
        zumbis.append(novo)
        ultimo_spawn_barulho = agora
        mapa.avisar("O Barulho do tiro atraiu um zumbi!")

def criar_fuzil_chao():
    """Deixa um fuzil próximo ao início para o jogador testar com E."""
    px, py = personagem.retangulo.center
    x, y = mapa.encontrar_objeto_livre((px + 240, py - 50), distancia_min=60)
    return criar_arma('Fuzil', x, y, municao=15, reserva=30)

def criar_submetralhadora_chao():
    px, py = personagem.retangulo.center

    x, y = mapa.encontrar_objeto_livre(
        (px + 270, py + 150), distancia_min=80
    )

    return criar_arma("Submetralhadora", x, y)

def criar_doze_chao():
    px, py = personagem.retangulo.center
    x, y = mapa.encontrar_objeto_livre(
        (px +350, py +120),
        distancia_min=80
    )

    return criar_arma("Doze", x, y)

def criar_itens():
    """Coloca objetos do jogo no mesmo cenário, em ruas transitáveis."""
    pos=personagem.retangulo.center
    p1=mapa.encontrar_objeto_livre(pos,distancia_min=80)
    p2=mapa.encontrar_objeto_livre((pos[0]+150,pos[1]),distancia_min=80)
    p3=mapa.encontrar_objeto_livre((pos[0]-150,pos[1]),distancia_min=80)
    p4=mapa.encontrar_objeto_livre((pos[0]+450,pos[1]),distancia_min=80)
    arma=criar_arma('Pistola', *p1)
    itens=[Item(tela,mapa,'taco',*p2),
           Item(tela,mapa,'medicamento',*p3),
           Item(tela,mapa,'marreta',*p4)]
    return arma,itens


def preparar_saque_personagem(player):
    """Recursos das caixas, separados da lista de atalhos do inventário."""
    player.armas_disponiveis = {}
    player.municoes = {}            # tipo interno -> quantidade de reserva
    player.kits_medicos = 0


def registrar_arma(player, arma):
    """Guarda a arma em um dos nove espa?os da hotbar."""
    slots = player.inventario.slots

    if arma.nome in player.armas_disponiveis:
        return False

    indice_livre = next(
        (i for i in range(9) if slots[i].item is None),
        None
    )

    if indice_livre is None:
        return False

    restante = player.inventario.adicionar(arma.nome, 1, 1)
    if restante > 0:
        return False

    categoria = tipo_municao(arma.nome)
    player.municoes[categoria] = (
        player.municoes.get(categoria, 0) + arma.reserva
    )

    player.armas_disponiveis[arma.nome] = arma
    arma.reserva = player.municoes[categoria]

    hud.slot_selecionado = indice_livre
    player.arma = arma
    player.item_equipado = arma.nome
    return True



def atualizar_arma_equipada(player):
    """Atualiza a arma conforme o slot selecionado na hotbar."""
    slots = player.inventario.slots
    indice = hud.slot_selecionado

    selecionado = (
        slots[indice].item
        if 0 <= indice < 9
        else None
    )

    player.item_equipado = selecionado
    player.arma = player.armas_disponiveis.get(selecionado)

    if player.arma is not None:
        categoria = tipo_municao(player.arma.nome)
        player.arma.reserva = player.municoes.get(
            categoria, player.arma.reserva
        )



def aplicar_saque(recompensa):
    """Adiciona recompensas de móveis sem exigir novo código no mapa TMX."""
    if not recompensa:
        return
    tipo = recompensa['tipo']
    if tipo == 'vazio':
        mapa.avisar('Não havia nada útil neste objeto.')
    elif tipo == 'kit_medico':
        quantidade = int(recompensa.get('quantidade', 1))
        personagem.kits_medicos += quantidade
        mapa.avisar(f'Você encontrou {quantidade} kit médico! Aperte H para usar.')
    elif tipo == 'municao':
        categoria = recompensa['tipo_municao']
        quantidade = int(recompensa['quantidade'])
        personagem.municoes[categoria] = personagem.municoes.get(categoria, 0) + quantidade
        atualizar_arma_equipada(personagem)
        mapa.avisar(f'+{quantidade} de munição ({categoria}) na reserva.')
    elif tipo == 'arma':
        nome = recompensa['nome']
        arma = criar_arma(nome, *personagem.retangulo.center, reserva=0)
        if registrar_arma(personagem, arma):
            mapa.avisar(f'Você encontrou: {nome}! Equipada na barra.')
        else:
            categoria = tipo_municao(nome)
            personagem.municoes[categoria] = personagem.municoes.get(categoria, 0) + 12
            atualizar_arma_equipada(personagem)
            mapa.avisar('Inventário cheio ou arma repetida: +12 de munição.')


preparar_saque_personagem(personagem)
arma_chao,itens_mapa=criar_itens()
fuzil_chao=criar_fuzil_chao()
submetralhadora_chao = criar_submetralhadora_chao()
doze_chao=criar_doze_chao()
# Fontes
fonte = pygame.font.SysFont("comicsans", 30)

caminho_fonte = (
    Path(__file__).resolve().parent
    / "fontes"
    / "BebasNeue-Regular.ttf"
)

fonte_do_titulo = pygame.font.Font(str(caminho_fonte), 100)
fonte_botao = pygame.font.Font(str(caminho_fonte), 60)
fonte_pegar = pygame.font.Font(None, 25)
menu_pausa = MenuPausa(LARGURA, ALTURA, caminho_fonte)

# Captura do mundo no instante em que ESC foi apertado.
fundo_pausa = None
inicio_pausa = 0


# Botões do menu
botao_jogar = pygame.Rect(490, 280, 300, 65)
botao_carregar_menu = pygame.Rect(490, 360, 300, 65)
botao_sair = pygame.Rect(490, 440, 300, 65)

# Tela de partidas: 3 slots, Salvar / Carregar / Excluir / Voltar.
fonte_save = pygame.font.Font(None, 42)
fonte_save_pequena = pygame.font.Font(None, 30)
retangulos_slots = [pygame.Rect(330, 180 + i * 95, 620, 75) for i in range(3)]
botao_salvar_partida = pygame.Rect(330, 505, 145, 65)
botao_carregar_partida = pygame.Rect(490, 505, 145, 65)
botao_excluir_partida = pygame.Rect(650, 505, 145, 65)
botao_voltar_partida = pygame.Rect(810, 505, 140, 65)

# Confirmacao obrigatoria antes de excluir definitivamente uma partida.
botao_confirmar_exclusao = pygame.Rect(425, 414, 195, 60)
botao_cancelar_exclusao = pygame.Rect(660, 414, 195, 60)

rodando = True

hud = HUD(LARGURA, ALTURA)

tela_atual = "menu"
inventario_aberto = False
game_over = False

# Ao abrir a tela de save, o jogo pausa automaticamente.
origem_tela_save = "menu"
slot_selecionado_save = 1
aviso_save = ""
lista_slots = sistema_save.listar()

botao_anterior = None
mouse_pressionado_antes = False


def capturar_partida():
    """Converte o jogo em valores que podem ser gravados no banco."""
    arma = personagem.arma
    chao = arma_chao
    fuzil = fuzil_chao
    submetralhadora = submetralhadora_chao
    doze = doze_chao
    return {
        "versao": 1,
        "jogador": {
            "x": personagem.retangulo.centerx,
            "y": personagem.retangulo.centery,
            "vida": personagem.vida,
            "direcao": personagem.direcao,
             "itens": [
                slot.item
                for slot in personagem.inventario.slots
                if slot.item is not None
            ],
            "slots": [
                {
                    "item": slot.item,
                    "quantidade": slot.quantidade,
                    "limite_pilha": slot.limite_pilha
                }
                for slot in personagem.inventario.slots
            ],
            "slot_hud": hud.slot_selecionado,
            "kits_medicos": getattr(personagem, 'kits_medicos', 0),
            "municoes": dict(getattr(personagem, 'municoes', {})),
            "armas": {
                nome: {"nome": nome, "capacidade": equipada.capacidade,
                       "municao": equipada.municao, "reserva":
                           personagem.municoes.get(tipo_municao(nome), equipada.reserva)}
                for nome, equipada in getattr(personagem, 'armas_disponiveis', {}).items()
            },
            "arma": {
                "nome": arma.nome, "capacidade": arma.capacidade,
                "municao": arma.municao, "reserva": arma.reserva
            } if arma is not None else None,
        },
        "mapa": mapa.dados_para_save(),
        "noites": sistema_noites.dados_para_save(),
        "itens_chao": [
            {"nome": item.nome, "x": item.retangulo.x, "y": item.retangulo.y,
             "coletado": item.coletado}
            for item in itens_mapa
        ],
        "arma_chao": {
            "nome": chao.nome, "x": chao.retangulo.centerx,
            "y": chao.retangulo.centery, "capacidade": chao.capacidade,
            "municao": chao.municao, "reserva": chao.reserva
        } if chao is not None else None,
        "fuzil_chao": {
            "nome": fuzil.nome, "x": fuzil.retangulo.centerx,
            "y": fuzil.retangulo.centery, "capacidade": fuzil.capacidade,
            "municao": fuzil.municao, "reserva": fuzil.reserva
        } if fuzil is not None else None,
        "submetralhadora_chao": {
            "nome": submetralhadora.nome,
            "x": submetralhadora.retangulo.centerx,
            "y": submetralhadora.retangulo.centery,
            "capacidade": submetralhadora.capacidade,
            "municao": submetralhadora.municao,
            "reserva": submetralhadora.reserva,
        } if submetralhadora is not None else None,
        "doze_chao": {
            "nome": doze.nome,
            "x": doze.retangulo.centerx,
            "y": doze.retangulo.centery,
            "capacidade": doze.capacidade,
            "municao": doze.municao,
            "reserva": doze.reserva
        }if doze is not None else None,
    }


def construir_arma(dados, x, y):
    """A mesma fábrica funciona para todas as armas do catálogo."""
    return criar_arma(dados['nome'], x, y,
                      capacidade=dados['capacidade'],
                      municao=dados['municao'], reserva=dados['reserva'])


def restaurar_partida(dados):
    """Aplica dados no mapa, player, inventário, arma, itens e câmera."""
    global personagem, arma_chao, fuzil_chao, submetralhadora_chao, doze_chao
    global itens_mapa, zumbis, zumbis_exterior, interior_atual_id
    global game_over, inventario_aberto, ultimo_spawn, sistema_noites
    global max_zumbis, inter_spawn

    if dados.get("versao") != 1:
        raise ValueError("Versão do save incompatível")
    mapa.restaurar_save(dados["mapa"])
    sistema_noites = SistemaNoites()
    sistema_noites.restaurar_save(dados.get("noites", {}))
    max_zumbis = sistema_noites.limite_zumbis()
    inter_spawn = sistema_noites.intervalo_spawn()
    novo = Personagem(tela, mapa)
    jogador = dados["jogador"]
    novo.retangulo.center = (int(jogador["x"]), int(jogador["y"]))
    novo.vida = max(0, min(novo.vida_maxima, int(jogador["vida"])))
    novo.vivo = novo.vida > 0
    novo.direcao = jogador.get("direcao", "direita")
    preparar_saque_personagem(novo)

    slots_salvos = jogador.get("slots")

    if slots_salvos is not None:
        if len(slots_salvos) > 24:
            raise ValueError("O save possui mais de 24 slots.")

        tipo_slot = type(novo.inventario.slots[0])
        novo.inventario.slots = [tipo_slot(0) for _ in range(24)]

        for indice, info_slot in enumerate(slots_salvos):
            slot = novo.inventario.slots[indice]
            slot.item = info_slot.get("item")
            slot.quantidade = max(0, int(info_slot.get("quantidade", 0)))
            slot.limite_pilha = max(0, int(info_slot.get("limite_pilha", 0)))

            if slot.quantidade == 0:
                slot.item = None
                slot.limite_pilha = 0

        novo.inventario.slot_arrastado = None
    else:
        novo.inventario.itens = list(jogador.get("itens", []))
    novo.kits_medicos = max(0, int(jogador.get("kits_medicos", 0)))
    novo.municoes = {str(tipo): max(0, int(qtd))
                    for tipo, qtd in jogador.get("municoes", {}).items()}
    # Compatível com saves antigos, que tinham uma única arma no campo 'arma'.
    armas_salvas = jogador.get("armas")
    if armas_salvas is None:
        anterior = jogador.get("arma")
        armas_salvas = {anterior["nome"]: anterior} if anterior else {}
    for nome, dados_arma_salva in armas_salvas.items():
        if nome not in ARMAS:
            raise ValueError(f'Arma {nome} do save não cadastrada no catálogo.')
        equipada = construir_arma(dados_arma_salva, *novo.retangulo.center)
        novo.armas_disponiveis[nome] = equipada
        categoria = tipo_municao(nome)
        novo.municoes.setdefault(categoria, equipada.reserva)
        if not any(
            slot.item == nome
            for slot in novo.inventario.slots
        ):
            novo.inventario.adicionar(nome, 1, 1)
    personagem = novo
    hud.slot_selecionado = max(
        0, min(8, int(jogador.get("slot_hud", 0)))
    )
    atualizar_arma_equipada(personagem)

    itens_mapa = []
    for info in dados.get("itens_chao", []):
        item = Item(tela, mapa, info["nome"], int(info["x"]), int(info["y"]))
        item.coletado = bool(info.get("coletado", False))
        itens_mapa.append(item)

    info_chao = dados.get("arma_chao")
    arma_chao = (construir_arma(info_chao, info_chao["x"], info_chao["y"])
                 if info_chao else None)
    info_fuzil = dados.get("fuzil_chao")
    fuzil_chao = (construir_arma(info_fuzil, info_fuzil["x"], info_fuzil["y"])
                  if info_fuzil else None)
    # Saves antigos não têm esse campo; não cria uma arma extra ao carregá-los.
    info_submetralhadora = dados.get("submetralhadora_chao")
    submetralhadora_chao = (
        construir_arma(info_submetralhadora,
                       info_submetralhadora["x"], info_submetralhadora["y"])
        if info_submetralhadora else None)
    info_doze = dados.get("doze_chao")
    doze_chao = (
        construir_arma(
            info_doze,
            info_doze["x"],
            info_doze["y"]
        )
        if info_doze else None
    )


    projeteis.clear()
    zumbis = []
    zumbis_exterior = []
    zumbis_pendentes.clear()
    zumbis_interiores.clear()
    interior_atual_id = chave_interior_atual() if mapa.dentro else None
    game_over = not personagem.vivo
    inventario_aberto = False
    camera.seguir(personagem)
    camera.atualizar()
    ultimo_spawn = pygame.time.get_ticks()
    if not mapa.dentro and not game_over:
        for _ in range(max_zumbis):
            novo_zumbi = criar_zumbi()
            if novo_zumbi is not None:
                zumbis.append(novo_zumbi)


def iniciar_nova_partida():
    """Jogar sempre inicia do zero, sem tocar nos tres slots salvos."""
    global personagem, arma_chao, fuzil_chao, submetralhadora_chao
    global itens_mapa, zumbis, zumbis_exterior, interior_atual_id
    global game_over, inventario_aberto, ultimo_spawn, tela_atual, fundo_pausa
    global sistema_noites, max_zumbis, inter_spawn

    sistema_noites = SistemaNoites()
    max_zumbis = sistema_noites.limite_zumbis()
    inter_spawn = sistema_noites.intervalo_spawn()

    # Reinicia portas/objetos/interiores e coloca o personagem na primeira cidade.
    mapa.reiniciar()
    personagem = Personagem(tela, mapa)
    preparar_saque_personagem(personagem)
    personagem.retangulo.center = mapa.posicao_inicial
    camera.seguir(personagem)
    camera.atualizar()

    # Inventario, arma do chao, vida, HUD, projeteis e inimigos novos.
    hud.slot_selecionado = 0
    arma_chao, itens_mapa = criar_itens()
    fuzil_chao = criar_fuzil_chao()
    submetralhadora_chao = criar_submetralhadora_chao()
    projeteis.clear()
    zumbis = []
    zumbis_exterior = []
    zumbis_pendentes.clear()
    zumbis_interiores.clear()
    interior_atual_id = None
    game_over = False
    inventario_aberto = False
    ultimo_spawn = pygame.time.get_ticks()
    fundo_pausa = None

    for _ in range(max_zumbis):
        novo_zumbi = criar_zumbi()
        if novo_zumbi is not None:
            zumbis.append(novo_zumbi)

    tela_atual = "jogar"


def abrir_pausa():
    """Congela um quadro do mundo e abre as opcoes sem atualizar o jogo."""
    global tela_atual, fundo_pausa, inicio_pausa
    fundo_pausa = tela.copy()
    inicio_pausa = pygame.time.get_ticks()
    tela_atual = "pausa"


def abrir_mapa():
    """Abre o mapa com a mesma pausa temporal do menu ESC."""
    global tela_atual, inicio_pausa
    inicio_pausa = pygame.time.get_ticks()
    tela_atual = "mapa"


def retomar_jogo():
    """Retoma o mundo sem contabilizar tempo de pausa no spawn de zumbis."""
    global tela_atual, ultimo_spawn
    duracao = max(0, pygame.time.get_ticks() - inicio_pausa)
    ultimo_spawn += duracao
    # Preserva os contadores de animacao/ataque que usam get_ticks().
    personagem.ultimo_frame += duracao
    personagem.ultimo_ataque += duracao
    for arma in getattr(personagem, 'armas_disponiveis', {}).values():
        if arma.recarregando:
            arma.inicio_recarga += duracao
        arma.ultimo_disparo += duracao
    # A fila também fica congelada durante ESC / menus de save.
    zumbis_pendentes[:] = [
        (instante + duracao, z) for instante, z in zumbis_pendentes
    ]
    todos = zumbis + zumbis_exterior + [z for _, z in zumbis_pendentes]
    for grupo in zumbis_interiores.values():
        todos.extend(grupo)
    vistos = set()
    for zumbi in todos:
        if id(zumbi) in vistos:
            continue
        vistos.add(id(zumbi))
        zumbi.ultimo_frame += duracao
        zumbi.ultimo_ataque += duracao
        zumbi._ultima_busca += duracao
        # O tempo de atordoamento também fica pausado no menu ESC.
        if zumbi.atordoado_ate > inicio_pausa:
            zumbi.atordoado_ate += duracao
    tela_atual = "jogar"


def abrir_tela_save(origem):
    global tela_atual, origem_tela_save, aviso_save, lista_slots
    origem_tela_save = origem
    tela_atual = "saves"
    aviso_save = ""
    lista_slots = sistema_save.listar()


def salvar_slot_atual():
    global aviso_save, lista_slots
    if origem_tela_save not in ("jogar", "pausa") or game_over or not personagem.vivo:
        aviso_save = "Para salvar, entre numa partida ativa."
        return
    try:
        sistema_save.salvar(slot_selecionado_save, capturar_partida())
        lista_slots = sistema_save.listar()
        aviso_save = f"Partida salva no slot {slot_selecionado_save}!"
    except (OSError, ValueError) as erro:
        aviso_save = f"Falha ao salvar: {erro}"


def solicitar_exclusao_slot():
    """Abre a confirmacao apenas se o slot estiver ocupado."""
    global tela_atual, aviso_save
    if slot_selecionado_save not in lista_slots:
        aviso_save = "Este slot esta vazio. Nao ha nada para excluir."
        return
    aviso_save = ""
    tela_atual = "excluir_save"


def confirmar_exclusao_slot():
    """Exclui somente o slot selecionado; nunca apaga todo o banco."""
    global tela_atual, aviso_save, lista_slots
    try:
        removido = sistema_save.excluir(slot_selecionado_save)
        lista_slots = sistema_save.listar()
        aviso_save = (f"Slot {slot_selecionado_save} excluido com sucesso!"
                      if removido else "O slot selecionado ja esta vazio.")
    except (OSError, ValueError, sqlite3.Error) as erro:
        aviso_save = f"Nao foi possivel excluir: {erro}"
    tela_atual = "saves"


def carregar_slot_atual():
    global tela_atual, aviso_save
    try:
        dados = sistema_save.carregar(slot_selecionado_save)
        if dados is None:
            aviso_save = "Este slot ainda está vazio."
            return
        restaurar_partida(dados)
        tela_atual = "jogar"
        aviso_save = ""
        # Permite ouvir os sons do ambiente se o jogador iniciou pelo menu.
        if not canal_chuva.get_busy():
            canal_chuva.play(som_chuva, loops=-1)
        if not canal_vento.get_busy():
            canal_vento.play(som_vento, loops=-1)
    except (OSError, ValueError, KeyError, TypeError) as erro:
        aviso_save = f"Falha ao carregar: {erro}"


# Zumbis iniciais perto da primeira cidade.
for _ in range(max_zumbis):
    novo=criar_zumbi()
    if novo is not None:zumbis.append(novo)


# Início dos sons ambientes
canal_chuva.play(som_chuva, loops=-1, fade_ms=1000)
canal_vento.play(som_vento, loops=-1, fade_ms=1000)


# Loop principal
while rodando:

    dt = clock.tick(60) / 1000.0
    eventos = pygame.event.get()

    for evento in eventos:

        if evento.type == pygame.QUIT:
            rodando = False

        # Controles do teclado
        if evento.type == pygame.KEYDOWN and tela_atual == "jogar":

            if evento.key == pygame.K_m:
                abrir_mapa()
                continue

            if personagem.vivo and not game_over:

                if evento.key == pygame.K_r:
                    if personagem.arma is not None and personagem.item_equipado == personagem.arma.nome:
                        categoria = tipo_municao(personagem.arma.nome)
                        personagem.arma.reserva = personagem.municoes.get(categoria, 0)
                        if personagem.arma.iniciar_recarga(pygame.time.get_ticks()):
                            mapa.avisar('Recarregando ' + personagem.arma.nome + '...')

                elif evento.key == pygame.K_h:
                    if personagem.kits_medicos > 0 and personagem.vida < personagem.vida_maxima:
                        personagem.kits_medicos -= 1
                        personagem.vida = min(personagem.vida_maxima, personagem.vida + 40)
                        mapa.avisar(f'Kit médico usado! Vida: {personagem.vida}/{personagem.vida_maxima}')
                    elif personagem.kits_medicos <= 0:
                        mapa.avisar('Você não tem kits médicos. Vasculhe os móveis.')
                    else:
                        mapa.avisar('Sua vida já está cheia.')

                elif evento.key == pygame.K_ESCAPE:
                    abrir_pausa()

                elif evento.key == pygame.K_i:
                    inventario_aberto = not inventario_aberto

                elif evento.key == pygame.K_c:
                    mapa.mostrar_colisoes = not mapa.mostrar_colisoes

                elif evento.key == pygame.K_e:

                    # Portas e interações pertencem ao mapa TMX.
                    # Guarda onde o Zoio estava ANTES do teleporte para o prédio.
                    posicao_porta = personagem.retangulo.center
                    antes_dentro = mapa.dentro
                    mudou_cenario = (mapa.interagir(personagem)
                                    if mapa.alvo_interacao(personagem) else False)
                    if mapa.ultimo_loot is not None:
                        aplicar_saque(mapa.ultimo_loot)
                        mapa.ultimo_loot = None
                    if mudou_cenario:
                        projeteis.clear()
                        if mapa.dentro and not antes_dentro:
                            interior_atual_id = chave_interior_atual()
                            zumbis_exterior = []
                            zumbis_pendentes.clear()
                            agora_porta = pygame.time.get_ticks()

                            for inimigo in zumbis:
                                if not inimigo.vivo:
                                    continue
                                distancia = math.dist(
                                    inimigo.retangulo.center, posicao_porta
                                )
                                # Só os perseguidores próximos atravessam a porta.
                                if distancia <= 240:
                                    atraso = 2000 + len(zumbis_pendentes) * 500
                                    zumbis_pendentes.append(
                                        (agora_porta + atraso, inimigo)
                                    )
                                else:
                                    zumbis_exterior.append(inimigo)

                            # Retorna ao estado da mesma casa quando reentrar.
                            zumbis = zumbis_interiores.pop(interior_atual_id, [])

                        elif antes_dentro and not mapa.dentro:
                            # Mantém os inimigos vivos dentro da casa.
                            if interior_atual_id is not None:
                                zumbis_interiores[interior_atual_id] = [
                                    inimigo for inimigo in zumbis if inimigo.vivo
                                ]

                            # Quem ainda esperava para entrar volta ao exterior.
                            zumbis_exterior.extend(
                                inimigo for _, inimigo in zumbis_pendentes
                                if inimigo.vivo
                            )
                            zumbis_pendentes.clear()
                            zumbis = zumbis_exterior
                            zumbis_exterior = []
                            interior_atual_id = None

                        camera.atualizar()
                        continue

                    if mapa.dentro:
                        continue

                    for item in itens_mapa:
                        if (
                            not item.coletado
                            and item.esta_perto(personagem)
                        ):
                            limite_pilha = (
                                5 if item.nome == "medicamento" else 1
                            )

                            restante = personagem.inventario.adicionar(
                                item.nome, 1, limite_pilha
                            )

                            if restante == 0:
                                item.coletado = True
                                mapa.avisar(
                                    f"{item.nome.capitalize()} coletado!"
                                )
                            else:
                                mapa.avisar(
                                    "Invent?rio cheio! Libere um espa?o."
                                )

                    # Só coleta armas do chão ao pressionar E.
                    for nome_atributo, arma_no_mundo in (
                        ('arma_chao', arma_chao),
                        ('fuzil_chao', fuzil_chao),
                        ('submetralhadora_chao', submetralhadora_chao),
                        ('doze_chao', doze_chao),
                    ):
                        if arma_no_mundo is None or not arma_no_mundo.esta_perto(personagem):
                            continue
                        if registrar_arma(personagem, arma_no_mundo):
                            if nome_atributo == 'arma_chao':
                                arma_chao = None
                            elif nome_atributo == 'fuzil_chao':
                                fuzil_chao = None
                            elif nome_atributo == 'submetralhadora_chao':
                                submetralhadora_chao = None
                            elif nome_atributo == 'doze_chao':
                                doze_chao = None
                        else:
                            mapa.avisar('Arma repetida ou inventário cheio.')
                        break

            elif evento.key == pygame.K_ESCAPE and game_over:
                abrir_pausa()

            elif evento.key == pygame.K_r and game_over:
                iniciar_nova_partida()

        # Com o mapa completo aberto, M (ou ESC) retorna a partida.
        elif evento.type == pygame.KEYDOWN and tela_atual == "mapa":
            if evento.key in (pygame.K_m, pygame.K_ESCAPE):
                retomar_jogo()

        # Menu de pausa: ESC continua, S salva, V regula o som.
        elif evento.type == pygame.KEYDOWN and tela_atual == "pausa":
            if evento.key == pygame.K_ESCAPE:
                retomar_jogo()
            elif evento.key == pygame.K_s and personagem.vivo and not game_over:
                abrir_tela_save("pausa")
            elif evento.key == pygame.K_v:
                tela_atual = "volume"

        elif evento.type == pygame.KEYDOWN and tela_atual == "volume":
            if evento.key == pygame.K_ESCAPE:
                preferencias_audio.salvar()
                menu_pausa.arrastando = False
                tela_atual = "pausa"
            elif evento.key in (pygame.K_LEFT, pygame.K_RIGHT):
                incremento = -0.05 if evento.key == pygame.K_LEFT else 0.05
                preferencias_audio.ajustar(preferencias_audio.volume + incremento)
                aplicar_volume()
                preferencias_audio.salvar()
            elif evento.key == pygame.K_m:
                preferencias_audio.ajustar(0 if preferencias_audio.volume else 1)
                aplicar_volume()
                preferencias_audio.salvar()

        # Teclas da tela de partidas.
        elif evento.type == pygame.KEYDOWN and tela_atual == "saves":
            if evento.key == pygame.K_ESCAPE:
                tela_atual = origem_tela_save
            elif evento.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                slot_selecionado_save = evento.key - pygame.K_1 + 1
            elif evento.key == pygame.K_F5:
                salvar_slot_atual()
            elif evento.key == pygame.K_F9:
                carregar_slot_atual()
            elif evento.key == pygame.K_DELETE:
                solicitar_exclusao_slot()

        elif evento.type == pygame.KEYDOWN and tela_atual == "excluir_save":
            if evento.key == pygame.K_ESCAPE:
                tela_atual = "saves"
            elif evento.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                confirmar_exclusao_slot()

        # Deslizar o volume mantendo o botao esquerdo pressionado.
        elif evento.type == pygame.MOUSEMOTION and tela_atual == "volume":
            if menu_pausa.arrastando:
                preferencias_audio.ajustar(menu_pausa.volume_pelo_mouse(evento.pos))
                aplicar_volume()

        elif evento.type == pygame.MOUSEBUTTONUP and tela_atual == "volume":
            if evento.button == 1 and menu_pausa.arrastando:
                menu_pausa.arrastando = False
                preferencias_audio.salvar()

        elif (
            evento.type == pygame.MOUSEBUTTONUP
            and evento.button == 1
            and tela_atual == "jogar"
            and inventario_aberto
        ):
            origem = personagem.inventario.slot_arrastado

            if origem is not None:
                destino = personagem.inventario.obter_slot_mouse(evento.pos)

                if destino is not None and destino != origem:
                    personagem.inventario.trocar_slots(origem, destino)

                personagem.inventario.slot_arrastado = None
                atualizar_arma_equipada(personagem)

        # Controles do mouse
        elif evento.type == pygame.MOUSEBUTTONDOWN:

            if (
                evento.button == 1
                and tela_atual == "jogar"
                and inventario_aberto
            ):
                indice = personagem.inventario.obter_slot_mouse(evento.pos)

                if indice is not None:
                    if indice < 9:
                        hud.slot_selecionado = indice

                    slot_clicado = personagem.inventario.slots[indice]
                    if slot_clicado.item is not None:
                        personagem.inventario.slot_arrastado = indice

            elif (
                evento.button == 1
                and tela_atual == "menu"
                and not saindo
            ):

                if botao_jogar.collidepoint(evento.pos):

                    canal_clique.play(som_clique)
                    canal_transicao.play(som_transicao)

                    canal_chuva.fadeout(800)
                    canal_vento.fadeout(800)

                    # Jogar = partida nova; nunca reutiliza a partida em memoria.
                    iniciar_nova_partida()

                elif botao_carregar_menu.collidepoint(evento.pos):
                    canal_clique.play(som_clique)
                    abrir_tela_save("menu")

                elif botao_sair.collidepoint(evento.pos):

                    canal_clique.play(som_clique)
                    canal_chuva.fadeout(300)
                    canal_vento.fadeout(300)

                    saindo = True

            elif evento.button == 1 and tela_atual == "pausa":
                acao = menu_pausa.acao_pausa(evento.pos)
                if acao is not None:
                    canal_clique.play(som_clique)
                if acao == "continuar":
                    retomar_jogo()
                elif acao == "salvar" and personagem.vivo and not game_over:
                    abrir_tela_save("pausa")
                elif acao == "volume":
                    tela_atual = "volume"
                elif acao == "menu":
                    tela_atual = "menu"
                    # Ambiente do menu inicial; o jogo permanece em memoria.
                    if not canal_chuva.get_busy():
                        canal_chuva.play(som_chuva, loops=-1, fade_ms=600)
                    if not canal_vento.get_busy():
                        canal_vento.play(som_vento, loops=-1, fade_ms=600)
                elif acao == "sair":
                    rodando = False

            elif evento.button == 1 and tela_atual == "volume":
                if menu_pausa.botao_voltar.collidepoint(evento.pos):
                    preferencias_audio.salvar()
                    menu_pausa.arrastando = False
                    canal_clique.play(som_clique)
                    tela_atual = "pausa"
                else:
                    valor = menu_pausa.clicar_volume(evento.pos)
                    if valor is not None:
                        preferencias_audio.ajustar(valor)
                        aplicar_volume()

            elif evento.button == 1 and tela_atual == "saves":
                for numero, area in enumerate(retangulos_slots, start=1):
                    if area.collidepoint(evento.pos):
                        slot_selecionado_save = numero
                        break
                if botao_salvar_partida.collidepoint(evento.pos):
                    salvar_slot_atual()
                elif botao_carregar_partida.collidepoint(evento.pos):
                    carregar_slot_atual()
                elif botao_excluir_partida.collidepoint(evento.pos):
                    solicitar_exclusao_slot()
                elif botao_voltar_partida.collidepoint(evento.pos):
                    tela_atual = origem_tela_save

            elif evento.button == 1 and tela_atual == "excluir_save":
                if botao_confirmar_exclusao.collidepoint(evento.pos):
                    confirmar_exclusao_slot()
                elif botao_cancelar_exclusao.collidepoint(evento.pos):
                    tela_atual = "saves"

    if tela_atual != "jogar":
        mouse_pressionado_antes = False

    # Tela do menu
    if tela_atual == "menu":

        fundo_menu.atualizar(dt)
        fundo_menu.desenhar(tela)

        posicao_mouse = pygame.mouse.get_pos()

        botao_atual = None

        if botao_jogar.collidepoint(posicao_mouse):
            botao_atual = "jogar"

        elif botao_carregar_menu.collidepoint(posicao_mouse):
            botao_atual = "carregar"

        elif botao_sair.collidepoint(posicao_mouse):
            botao_atual = "sair"

        if (
            botao_atual is not None
            and botao_atual != botao_anterior
            and not saindo
        ):
            canal_clique.play(som_clique)

        botao_anterior = botao_atual

        # Título
        titulo_branco = fonte_do_titulo.render(
            "Zoio e os ",
            True,
            (255, 255, 255)
        )

        titulo_vermelho = fonte_do_titulo.render(
            "zumbis",
            True,
            (250, 30, 30)
        )

        largura_total = (
            titulo_branco.get_width()
            + titulo_vermelho.get_width()
        )

        x_titulo = (LARGURA - largura_total) // 2
        y_titulo = 170 - titulo_branco.get_height() // 2

        tela.blit(titulo_branco, (x_titulo, y_titulo))

        tela.blit(
            titulo_vermelho,
            (x_titulo + titulo_branco.get_width(), y_titulo)
        )

        # Botões
        pygame.draw.rect(
            tela,
            (45, 120, 45),
            botao_jogar,
            border_radius=20
        )

        pygame.draw.rect(
            tela,
            (45, 75, 130),
            botao_carregar_menu,
            border_radius=20
        )

        pygame.draw.rect(
            tela,
            (150, 40, 40),
            botao_sair,
            border_radius=20
        )

        # Efeito visual ao passar o mouse
        for botao in (botao_jogar, botao_carregar_menu, botao_sair):

            if botao.collidepoint(posicao_mouse):

                efeito = pygame.Surface(
                    botao.size,
                    pygame.SRCALPHA
                )

                efeito.fill((0, 0, 0, 120))
                tela.blit(efeito, botao.topleft)

        texto_jogar = fonte_botao.render(
            "Novo Jogo",
            True,
            (255, 255, 255)
        )

        texto_carregar = fonte_botao.render(
            "Carregar", True, (255, 255, 255)
        )

        texto_sair = fonte_botao.render(
            "Sair",
            True,
            (255, 255, 255)
        )

        tela.blit(
            texto_jogar,
            texto_jogar.get_rect(center=botao_jogar.center)
        )

        tela.blit(
            texto_carregar,
            texto_carregar.get_rect(center=botao_carregar_menu.center)
        )

        tela.blit(
            texto_sair,
            texto_sair.get_rect(center=botao_sair.center)
        )


    # Tela do mapa: nao executa o movimento, spawn ou relogio das noites.
    elif tela_atual == "mapa":
        minimapa.desenhar(tela, mapa, personagem, zumbis, completo=True)

    # O jogo nao e atualizado nos estados "pausa" / "volume" / "saves".
    elif tela_atual == "pausa":
        menu_pausa.desenhar_pausa(
            tela, fundo_pausa, pygame.mouse.get_pos(),
            personagem.vivo and not game_over,
        )

    elif tela_atual == "volume":
        menu_pausa.desenhar_volume(
            tela, fundo_pausa, preferencias_audio.volume, pygame.mouse.get_pos()
        )

    # Menu de save em tela própria: o mundo fica pausado.
    elif tela_atual in ("saves", "excluir_save"):
        tela.fill((16, 19, 26))
        titulo = fonte_do_titulo.render("PARTIDAS SALVAS", True, (245, 245, 245))
        tela.blit(titulo, titulo.get_rect(center=(LARGURA // 2, 85)))

        for numero, area in enumerate(retangulos_slots, start=1):
            esta_selecionado = numero == slot_selecionado_save
            cor = (52, 89, 124) if esta_selecionado else (37, 42, 53)
            pygame.draw.rect(tela, cor, area, border_radius=10)
            if esta_selecionado:
                pygame.draw.rect(tela, (185, 214, 246), area, width=3, border_radius=10)
            texto_slot = fonte_save.render(f"SLOT {numero}", True, "white")
            situacao = lista_slots.get(numero, "Vazio")
            texto_data = fonte_save_pequena.render(situacao, True, (210, 214, 222))
            tela.blit(texto_slot, (area.x + 20, area.y + 13))
            tela.blit(texto_data, (area.x + 250, area.y + 23))

        pode_salvar = origem_tela_save in ("jogar", "pausa") and not game_over and personagem.vivo
        botoes = (
            (botao_salvar_partida, "SALVAR", (50, 130, 65) if pode_salvar else (70, 75, 80)),
            (botao_carregar_partida, "CARREGAR", (48, 90, 155)),
            (botao_excluir_partida, "EXCLUIR", (151, 44, 50)),
            (botao_voltar_partida, "VOLTAR", (95, 83, 93)),
        )
        for area, rotulo, cor in botoes:
            pygame.draw.rect(tela, cor, area, border_radius=10)
            texto_btn = fonte_save_pequena.render(rotulo, True, "white")
            tela.blit(texto_btn, texto_btn.get_rect(center=area.center))

        dica = fonte_save_pequena.render(
            "ESC: voltar | F5: salvar | F9: carregar | DEL: excluir",
            True, (188, 193, 204))
        tela.blit(dica, dica.get_rect(center=(LARGURA // 2, 615)))
        if aviso_save:
            texto_aviso = fonte_save_pequena.render(aviso_save[:85], True, (255, 223, 130))
            tela.blit(texto_aviso, texto_aviso.get_rect(center=(LARGURA // 2, 665)))

        if tela_atual == "excluir_save":
            # Dialogo modal: o usuario precisa confirmar antes de perder o save.
            fundo_escuro = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            fundo_escuro.fill((0, 0, 0, 195))
            tela.blit(fundo_escuro, (0, 0))
            painel_confirmacao = pygame.Rect(300, 225, 680, 315)
            pygame.draw.rect(tela, (30, 34, 43), painel_confirmacao, border_radius=18)
            pygame.draw.rect(tela, (175, 60, 62), painel_confirmacao, 3, border_radius=18)
            titulo_confirma = fonte_save.render("EXCLUIR PARTIDA?", True, (255, 233, 233))
            tela.blit(titulo_confirma, titulo_confirma.get_rect(center=(LARGURA//2, 285)))
            legenda_confirma = fonte_save_pequena.render(
                f"O progresso do SLOT {slot_selecionado_save} sera apagado permanentemente.",
                True, (228, 231, 237))
            tela.blit(legenda_confirma, legenda_confirma.get_rect(center=(LARGURA//2, 346)))
            legenda_irreversivel = fonte_save_pequena.render(
                "Esta acao nao pode ser desfeita!", True, (235, 153, 153))
            tela.blit(legenda_irreversivel, legenda_irreversivel.get_rect(center=(LARGURA//2, 378)))
            for area, rotulo, cor in (
                (botao_confirmar_exclusao, "EXCLUIR", (155, 46, 48)),
                (botao_cancelar_exclusao, "CANCELAR", (66, 86, 109)),
            ):
                pygame.draw.rect(tela, cor, area, border_radius=11)
                legenda = fonte_save_pequena.render(rotulo, True, "white")
                tela.blit(legenda, legenda.get_rect(center=area.center))

    # Tela do jogo
    elif tela_atual == "jogar":

        # Atualiza o relogio somente durante a partida, nunca no menu/ESC.
        if personagem.vivo and not game_over and not sistema_noites.vitoria:
            evento_noite = sistema_noites.atualizar(dt)
            max_zumbis = sistema_noites.limite_zumbis()
            inter_spawn = sistema_noites.intervalo_spawn()
            if evento_noite == 'noite':
                # Os zumbis que ja existem tambem acompanham a dificuldade.
                # Mantemos a proporcao de vida dos inimigos ja feridos.
                for inimigo in zumbis + zumbis_exterior:
                    sistema_noites.aplicar_status(inimigo, manter_proporcao=True)
                # A primeira leva da noite pode chegar imediatamente.
                ultimo_spawn = pygame.time.get_ticks() - inter_spawn
                mapa.avisar(f'Noite {sistema_noites.noite}: mais zumbis, vida e dano!')
            elif evento_noite == 'dia':
                mapa.avisar('Amanheceu! Procure municao e kits medicos.')

        hud.atualizar(eventos)

        slots = personagem.inventario.slots

        item_selecionado = (
            slots[hud.slot_selecionado].item
            if 0 <= hud.slot_selecionado < 9
            else None
        )

        atualizar_arma_equipada(personagem)

        if personagem.vivo and not game_over and not sistema_noites.vitoria:
            personagem.atualizar(permitir_ataque=not inventario_aberto)

            # Recarregar continua após trocar o slot do inventário.
            agora = pygame.time.get_ticks()
            for arma_guardada in personagem.armas_disponiveis.values():
                categoria = tipo_municao(arma_guardada.nome)
                arma_guardada.reserva = personagem.municoes.get(categoria, 0)
                if arma_guardada.atualizar_recarga(agora):
                    personagem.municoes[categoria] = arma_guardada.reserva
                    mapa.avisar(arma_guardada.nome + ' recarregado!')

            # O tiro segue a direção do Zoio (W/A/S/D), não o cursor.
            # Mantém os disparos automáticos e os intervalos de cada arma.

            # O fuzil atira continuamente ao segurar o mouse; pistola, um
            # disparo por clique. Cada arma usa a propria cadencia.
            # ============================================
            # DISPAROS NA DIRECAO DO MOUSE
            # ============================================

            pressionado = bool(pygame.mouse.get_pressed()[0])
            arma_ativa = personagem.arma if not inventario_aberto else None

            if (
                    pressionado
                    and arma_ativa is not None
                    and (
                    arma_ativa.automatico
                    or not mouse_pressionado_antes
            )
            ):

                # Direcao do mouse
                mx, my = pygame.mouse.get_pos()

                dx = mx + camera.camera_x - personagem.retangulo.centerx
                dy = my + camera.camera_y - personagem.retangulo.centery

                comprimento = math.hypot(dx, dy)

                if comprimento > 0 and arma_ativa.disparar(agora):

                    dx /= comprimento
                    dy /= comprimento

                    # Personagem olha para o mouse
                    personagem.direcao = (
                        ('direita' if dx > 0 else 'esquerda')
                        if abs(dx) > abs(dy)
                        else ('baixo' if dy > 0 else 'cima')
                    )

                    px = personagem.retangulo.centerx + dx * 15
                    py = personagem.retangulo.centery + dy * 15

                    # ====================================
                    # DOZE - CINCO PROJETEIS
                    # ====================================

                    if arma_ativa.nome == "Doze":

                        desvios = (-0.32, -0.16, 0, 0.16, 0.32)

                        for angulo in desvios:
                            vx = (
                                    dx * math.cos(angulo)
                                    - dy * math.sin(angulo)
                            )

                            vy = (
                                    dx * math.sin(angulo)
                                    + dy * math.cos(angulo)
                            )

                            projeteis.append(
                                Projetil(
                                    tela,
                                    px - 3,
                                    py - 3,
                                    6,
                                    6,
                                    arma_ativa.velocidade_projetil,
                                    vx,
                                    vy,
                                    dano=arma_ativa.dano / 5,
                                    alcance=arma_ativa.alcance
                                )
                            )

                    else:

                        # Outras armas continuam normais
                        projeteis.append(
                            Projetil(
                                tela,
                                px - 3,
                                py - 3,
                                6,
                                6,
                                arma_ativa.velocidade_projetil,
                                dx,
                                dy,
                                dano=arma_ativa.dano,
                                alcance=arma_ativa.alcance
                            )
                        )

                    if arma_ativa.nome == "Fuzil":
                        som_fuzil.play()
                        tentar_spawn_por_barulho(
                            arma_ativa,
                            agora
                        )

                    if arma_ativa.nome in CHANCE_BARULHO:
                        tentar_spawn_por_barulho(
                            arma_ativa, agora
                        )

            mouse_pressionado_antes = pressionado

            '''pressionado = bool(pygame.mouse.get_pressed()[0])
            arma_ativa = personagem.arma if not inventario_aberto else None
            direcoes_tiro = {
                "cima": (0, -1),
                "baixo": (0, 1),
                "esquerda": (-1, 0),
                "direita": (1, 0),
            }
            if (pressionado and arma_ativa is not None and
                    (arma_ativa.automatico or not mouse_pressionado_antes)):
                dx, dy = direcoes_tiro[personagem.direcao]
                if arma_ativa.disparar(agora):
                    px = personagem.retangulo.centerx + dx * 15
                    py = personagem.retangulo.centery + dy * 15
                    projeteis.append(Projetil(
                        tela, px - 3, py - 3, 6, 6,
                        arma_ativa.velocidade_projetil, dx, dy,
                        dano=arma_ativa.dano, alcance=arma_ativa.alcance
                    ))
                    if arma_ativa.nome == 'Fuzil':
                        som_fuzil.play()
                        tentar_spawn_por_barulho(arma_ativa, agora)
            mouse_pressionado_antes = pressionado'''

        if personagem.vida <= 0:

            personagem.vida = 0
            personagem.vivo = False
            game_over = True
            inventario_aberto = False

        camera.atualizar()

        mapa.desenhar()

        # Pistola, fuzil e submetralhadora no chão: só desenha e mostra o aviso.
        if not mapa.dentro:
            for arma_no_chao in (arma_chao, fuzil_chao, submetralhadora_chao, doze_chao):
                if arma_no_chao is None:
                    continue
                arma_no_chao.desenhar_chao(tela, camera)
                if personagem.vivo and not game_over and arma_no_chao.esta_perto(personagem):
                    aviso = fonte_pegar.render(
                        f'E - Pegar {arma_no_chao.nome}', True, (255, 255, 255)
                    )
                    x = arma_no_chao.retangulo.centerx - camera.camera_x
                    y = arma_no_chao.retangulo.top - camera.camera_y - 18
                    tela.blit(aviso, aviso.get_rect(center=(x, y)))

        # Itens no chão
        for item in itens_mapa if not mapa.dentro else []:

            if not item.coletado:

                item.desenhar()

                if item.esta_perto(personagem):

                    aviso = fonte_pegar.render(
                        f"E - Pegar {item.nome}",
                        True,
                        (255, 255, 255)
                    )

                    x_aviso = item.retangulo.centerx - camera.camera_x
                    y_aviso = item.retangulo.top - camera.camera_y - 18

                    tela.blit(
                        aviso,
                        aviso.get_rect(center=(x_aviso, y_aviso))
                    )

        if personagem.vivo:
            personagem.desenhar()

        # Taco e marreta: um acerto por golpe, com danos e intervalos diferentes.
        # O cooldown de 1,4 s e iniciado em Personagem.atualizar(),
        # inclusive se o golpe errar. Armas de fogo nao sao afetadas.
        if (personagem.vivo and not game_over and not sistema_noites.vitoria
                and personagem.atacando and personagem.area_ataque is not None):
            for zumbi in zumbis:
                if zumbi.vivo and personagem.area_ataque.colliderect(zumbi.hitbox_corpo):
                    dano = (personagem.DANO_MARRETA
                            if personagem.item_equipado == 'marreta'
                            else personagem.DANO_TACO)
                    zumbi.vida = max(0, zumbi.vida - dano)
                    if zumbi.vida == 0:
                        zumbi.vivo = False
                    else:
                        zumbi.atordoar(1500 if personagem.item_equipado == 'marreta' else 1200)

        # Contagem de zumbis vivos
        DISTANCIA_DESPAWN = 2000

        if (
            not mapa.dentro
            and personagem.vivo
            and not game_over
            and not sistema_noites.vitoria
        ):
            px, py = personagem.retangulo.center

            vivos_antes = sum(1 for z in zumbis if z.vivo)

            zumbis[:] = [
                z for z in zumbis
                if z.vivo and (
                    (z.retangulo.centerx - px) ** 2
                    + (z.retangulo.centery - py) ** 2
                ) <= DISTANCIA_DESPAWN ** 2
            ]

            vivos_depois = len(zumbis)

            if vivos_depois < vivos_antes:
                ultimo_spawn = (
                    pygame.time.get_ticks() - inter_spawn - 1
                )

        zumbis_vivos = sum(1 for z in zumbis if z.vivo)

        # Criação de novos zumbis
        tempo = pygame.time.get_ticks()

        if (
            not game_over
            and personagem.vivo
            and not sistema_noites.vitoria
            and not mapa.dentro
            and zumbis_vivos < max_zumbis
            and tempo - ultimo_spawn > inter_spawn
        ):

            novo=criar_zumbi()
            if novo is not None:zumbis.append(novo)

            ultimo_spawn = tempo

        # Transfere perseguidores da fila para a casa, respeitando colisões.
        atualizar_entrada_zumbis()

        # Atualização e desenho dos zumbis
        for zumbi in zumbis:

            zumbi.outros_zumbis = []

            if personagem.vivo and not game_over and not sistema_noites.vitoria and zumbi.vivo:
                zumbi.atualizar()

            if zumbi.vivo:
                zumbi.desenhar()
                # Mostra a colisao real do zumbi
                rect_debug = zumbi.retangulo.move(
                    -camera.camera_x,
                    -camera.camera_y
                )

                '''pygame.draw.rect(
                    tela,
                    (255, 0, 0),
                    rect_debug,
                    2
                )'''

        # Atualização dos projéteis
        projeteis_remover = []

        for projetil in projeteis:

            projetil.atualizar()

            if (
                projetil.distancia_percorrida >= projetil.alcance
                or projetil.retangulo.left > mapa.largura
                or projetil.retangulo.right < 0
                or projetil.retangulo.bottom < 0
                or projetil.retangulo.top > mapa.altura
            ):

                projeteis_remover.append(projetil)
                continue

            if mapa.pode_andar(projetil.retangulo) is False:

                projeteis_remover.append(projetil)
                continue

            projetil.desenhar(camera)

            for zumbi in zumbis:

                if zumbi.vivo and projetil.retangulo.colliderect(zumbi.hitbox_corpo):

                    zumbi.vida -= projetil.dano
                    projeteis_remover.append(projetil)

                    if zumbi.vida <= 0:
                        zumbi.vivo = False

                    break

        for projetil in projeteis_remover:
            projeteis.remove(projetil)

        # Cor e relogio das noites: desenha depois do mundo e antes do HUD.
        sistema_noites.desenhar(tela)

        # Aviso de interação com porta/objetos (sem substituir o HUD antigo).
        if personagem.vivo and not game_over:
            alvo=mapa.alvo_interacao(personagem)
            if alvo:
                descricao=alvo[0]['props'].get('descricao','Interagir')
                texto=fonte_pegar.render('E - '+descricao,True,(255,230,130))
                tela.blit(texto,(18,16))
            if mapa.mensagem and pygame.time.get_ticks()<mapa.mensagem_ate:
                texto=fonte_pegar.render(mapa.mensagem,True,(225,245,215))
                tela.blit(texto,(18,46))
            rotulo=('Interior: '+mapa.nome_interior) if mapa.dentro else 'Cidade - mapa por chunks'
            legenda=fonte_pegar.render(rotulo,True,(230,230,230))
            tela.blit(legenda,(18,75))

        # Mira simples na tela, sem interferir na física do mapa.
        if personagem.arma is not None and personagem.vivo and not game_over and not inventario_aberto:
            ponto = pygame.mouse.get_pos()
            pygame.draw.circle(tela, (230, 225, 170), ponto, 10, 1)
            pygame.draw.circle(tela, (235, 235, 235), ponto, 2)

        # HUD
        if personagem.vivo and not game_over:

            hud.desenhar(
                tela,
                personagem.vida,
                personagem.vida_maxima,
                personagem.inventario.slots,
                personagem.arma,
                personagem.kits_medicos,
                personagem.municoes,
                personagem.armas_disponiveis
            )

        # Miniatura do mundo perto do Zoio; M abre a visao completa.
        if personagem.vivo and not game_over:
            minimapa.desenhar(tela, mapa, personagem, zumbis)

        # Inventário aberto
        if inventario_aberto and personagem.vivo and not game_over:
            personagem.inventario.desenhar(
                tela, personagem.armas_disponiveis
            )
            indice_arrastado = personagem.inventario.slot_arrastado

            if indice_arrastado is not None:
                slot_arrastado = personagem.inventario.slots[indice_arrastado]
                mx, my = pygame.mouse.get_pos()
                arma_arrastada = personagem.armas_disponiveis.get(
                    slot_arrastado.item
                )

                if arma_arrastada is not None:
                    icone = arma_arrastada.icone
                    icone_rect = icone.get_rect(center=(mx, my))
                    tela.blit(icone, icone_rect)
                elif slot_arrastado.item is not None:
                    fonte_arraste = pygame.font.Font(None, 24)
                    texto_arraste = fonte_arraste.render(
                        f"{slot_arrastado.item} x{slot_arrastado.quantidade}",
                        True, (255, 255, 255)
                    )
                    tela.blit(
                        texto_arraste,
                        texto_arraste.get_rect(center=(mx, my))
                    )

            fonte_recursos = pygame.font.Font(None, 27)
            resumo = (f"Kits médicos: {personagem.kits_medicos} (H para usar)"
                      + "   |   Munição guardada: "
                      + ", ".join(f"{tipo}: {qtd}" for tipo, qtd in personagem.municoes.items()))
            texto_recursos = fonte_recursos.render(resumo[:94], True, (231, 238, 207))
            tela.blit(texto_recursos, (250, 560))

        # Game Over
        if game_over:

            camada = pygame.Surface((LARGURA, ALTURA))
            camada.set_alpha(150)
            camada.fill((0, 0, 0))

            tela.blit(camada, (0, 0))

            texto_game_over = fonte_do_titulo.render(
                "GAME OVER",
                True,
                (255, 0, 0)
            )

            texto_reiniciar = fonte_botao.render(
                "Pressione R para reiniciar",
                True,
                (255, 255, 255)
            )

            tela.blit(
                texto_game_over,
                texto_game_over.get_rect(
                    center=(LARGURA // 2, ALTURA // 2 - 50)
                )
            )

            tela.blit(
                texto_reiniciar,
                texto_reiniciar.get_rect(
                    center=(LARGURA // 2, ALTURA // 2 + 50)
                )
            )

    # Encerramento do jogo após o som do clique
    if saindo and not canal_clique.get_busy():
        rodando = False

    pygame.display.update()


# Persiste o ultimo volume mesmo ao fechar a janela diretamente.
try:
    preferencias_audio.salvar()
except OSError:
    pass
pygame.quit()