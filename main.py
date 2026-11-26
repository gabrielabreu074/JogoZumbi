
import pygame
import random
from pathlib import Path
import math

from codigo.mapa import Mapa
from codigo.personagem import Personagem
from codigo.camera import Camera
from codigo.zumbi import Zumbi
from codigo.hud import HUD
from codigo.item import Item
from codigo.fundo_menu import FundoMenu
from codigo.arma import Arma
from codigo.projetil import Projetil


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

som_chuva.set_volume(0.25)
som_vento.set_volume(0.15)
som_clique.set_volume(0.50)
som_transicao.set_volume(0.40)

canal_chuva = pygame.mixer.Channel(0)
canal_vento = pygame.mixer.Channel(1)
canal_clique = pygame.mixer.Channel(2)
canal_transicao = pygame.mixer.Channel(3)

saindo = False


# Configurações da janela
LARGURA = 1280
ALTURA = 720

tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Jogo Zumbi")

fundo_menu = FundoMenu(LARGURA, ALTURA)
clock = pygame.time.Clock()


# Configurações do mapa e dos zumbis
posicoes_spawn = [
    (500, 370),
    (800, 250),
    (300, 250),
    (1000, 370),
    (700, 100),
    (300, 500),
    (900, 500),
    (1100, 200)
]

ultimo_spawn = 0
inter_spawn = 3000
max_zumbis = 5
zumbis_vivos = 0

camera = Camera()
mapa = Mapa(tela, camera)
personagem = Personagem(tela, mapa)


# Armas e itens no mapa
arma_chao = Arma(
    "Pistola",
    str(Path(__file__).resolve().parent / "imagens" / "armas" / "pistola.png"),
    130,
    120
)

taco_chao = Item(tela, mapa, "taco", 100, 80)
itens_mapa = [taco_chao]
quantidade_medicamentos = 3
for i in range(quantidade_medicamentos):
    linha = random.randint(0, len(mapa.mapa) - 1)
    coluna = random.randint(0, len(mapa.mapa[0]) - 1)
    x = coluna * mapa.tamanho_tile
    y = linha * mapa.tamanho_tile
    posicao_ocupada = False
    for item in itens_mapa:
        if item.retangulo.x == x and item.retangulo.y == y:
            posicao_ocupada = True
    while mapa.mapa[linha][coluna] != 1 or posicao_ocupada:
        linha = random.randint(0, len(mapa.mapa) - 1)
        coluna = random.randint(0, len(mapa.mapa[0]) - 1)
        x = coluna * mapa.tamanho_tile
        y = linha * mapa.tamanho_tile
        posicao_ocupada = False
        for item in itens_mapa:
            if item.retangulo.x == x and item.retangulo.y == y:
                posicao_ocupada = True
    medicamento = Item(tela, mapa, "medicamento", x, y)
    itens_mapa.append(medicamento)



    medicamento = Item(tela,mapa,"medicamento",x,y)
    itens_mapa.append(medicamento)

largura_mapa = mapa.tamanho_tile * len(mapa.mapa[0])
altura_mapa = mapa.tamanho_tile * len(mapa.mapa)


zumbis = []
projeteis = []

camera.seguir(personagem)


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


# Botões do menu
botao_jogar = pygame.Rect(490, 280, 300, 70)
botao_sair = pygame.Rect(490, 440, 300, 70)

rodando = True

hud = HUD(LARGURA, ALTURA)

tela_atual = "menu"
inventario_aberto = False
game_over = False

botao_anterior = None


# Criação inicial dos zumbis
for i in range(max_zumbis):
    x = posicoes_spawn[i][0]
    y = posicoes_spawn[i][1]

    zumbi = Zumbi(tela, mapa, x, y)
    zumbis.append(zumbi)
    zumbi.seguir(personagem)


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

            if personagem.vivo and not game_over:

                if evento.key == pygame.K_r:
                    if (
                        personagem.item_equipado == "Pistola"
                        and personagem.arma is not None
                        and hud.slot_selecionado == 0
                    ):
                        personagem.arma.recarregar()

                elif evento.key == pygame.K_i:
                    inventario_aberto = not inventario_aberto

                elif evento.key == pygame.K_e:

                    for item in itens_mapa:
                        if (
                            not item.coletado
                            and personagem.retangulo.colliderect(item.retangulo)
                        ):
                            limite_pilha = 0
                            if item.nome == "medicamento":
                                limite_pilha = 5
                            elif item.nome == "taco":
                                limite_pilha = 1

                            personagem.inventario.adicionar(item.nome, 1, limite_pilha)
                            item.coletado = True

                    if (
                        arma_chao is not None
                        and personagem.arma is None
                        and arma_chao.esta_perto(personagem)
                    ):
                        personagem.arma = arma_chao
                        personagem.inventario.adicionar(arma_chao.nome, 1, 1)
                        arma_chao = None
                        hud.slot_selecionado = 0

            elif evento.key == pygame.K_r and game_over:

                personagem = Personagem(tela, mapa)

                arma_chao = Arma(
                    "Pistola",
                    str(Path(__file__).resolve().parent / "imagens" / "armas" / "pistola.png"),
                    130,
                    120
                )

                projeteis.clear()
                hud.slot_selecionado = 0

                zumbis = []

                for i in range(max_zumbis):
                    x = posicoes_spawn[i][0]
                    y = posicoes_spawn[i][1]

                    zumbi = Zumbi(tela, mapa, x, y)
                    zumbis.append(zumbi)
                    zumbi.seguir(personagem)

                camera.seguir(personagem)

                inventario_aberto = False
                game_over = False
                ultimo_spawn = pygame.time.get_ticks()

                for item in itens_mapa:
                    item.coletado = False

        # Controles do mouse
        elif evento.type == pygame.MOUSEBUTTONDOWN:

            if (
                evento.button == 1
                and tela_atual == "menu"
                and not saindo
                and not inventario_aberto
            ):

                if botao_jogar.collidepoint(evento.pos):

                    canal_clique.play(som_clique)
                    canal_transicao.play(som_transicao)

                    canal_chuva.fadeout(800)
                    canal_vento.fadeout(800)

                    tela_atual = "jogar"
                    ultimo_spawn = pygame.time.get_ticks()

                elif botao_sair.collidepoint(evento.pos):

                    canal_clique.play(som_clique)
                    canal_chuva.fadeout(300)
                    canal_vento.fadeout(300)

                    saindo = True

            if inventario_aberto and evento.button == 1:
                slot_clicado = personagem.inventario.obter_slot_mouse(evento.pos)
                if slot_clicado is not None:
                    if personagem.inventario.slots[slot_clicado].item is not None:
                        personagem.inventario.slot_arrastado = slot_clicado

        elif evento.type == pygame.MOUSEBUTTONUP:
            if inventario_aberto and evento.button == 1 and personagem.inventario.slot_arrastado is not None:
                slot_destino = personagem.inventario.obter_slot_mouse(evento.pos)
                if slot_destino is not None:
                    origem = personagem.inventario.slots[personagem.inventario.slot_arrastado]
                    destino = personagem.inventario.slots[slot_destino]
                    if destino.item is None:
                        destino.item = origem.item
                        origem.item = None
                        destino.quantidade = origem.quantidade
                        origem.quantidade = 0
                    else:
                        item_temporario = destino.item
                        quantidade_temporaria = destino.quantidade
                        destino.item = origem.item
                        destino.quantidade = origem.quantidade
                        origem.item = item_temporario
                        origem.quantidade = quantidade_temporaria
                personagem.inventario.slot_arrastado = None

            elif evento.type == pygame.MOUSEMOTION:
                if personagem.inventario.slot_arrastado is not None:
                    slot = personagem.inventario.slots[personagem.inventario.slot_arrastado]
                    nome = slot.item
                    retangulo = personagem.arma.icone.get_rect(center=evento.pos)
                    tela.blit(personagem.arma.icone, retangulo)

            elif (
                evento.button == 1
                and tela_atual == "jogar"
                and not saindo
            ):

                if (
                    personagem.item_equipado == "Pistola"
                    and personagem.arma is not None
                    and personagem.arma.municao > 0
                ):

                    mouse_x, mouse_y = pygame.mouse.get_pos()

                    mouse_mapa_x = mouse_x + camera.camera_x
                    mouse_mapa_y = mouse_y + camera.camera_y

                    dirx = mouse_mapa_x - personagem.retangulo.centerx
                    diry = mouse_mapa_y - personagem.retangulo.centery

                    comprimento = math.sqrt(dirx ** 2 + diry ** 2)

                    if comprimento > 0:

                        dirx = dirx / comprimento
                        diry = diry / comprimento

                        if (
                            (personagem.direcao == "direita" and dirx > 0)
                            or (personagem.direcao == "esquerda" and dirx < 0)
                            or (personagem.direcao == "cima" and diry < 0)
                            or (personagem.direcao == "baixo" and diry > 0)
                        ):

                            bala = Projetil(
                                tela,
                                personagem.retangulo.centerx - 3,
                                personagem.retangulo.centery - 3,
                                6,
                                6,
                                10,
                                dirx,
                                diry
                            )

                            projeteis.append(bala)
                            personagem.arma.municao -= 1

    # Tela do menu
    if tela_atual == "menu":

        fundo_menu.atualizar(dt)
        fundo_menu.desenhar(tela)

        posicao_mouse = pygame.mouse.get_pos()

        botao_atual = None

        if botao_jogar.collidepoint(posicao_mouse):
            botao_atual = "jogar"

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
            (150, 40, 40),
            botao_sair,
            border_radius=20
        )

        # Efeito visual ao passar o mouse
        for botao in (botao_jogar, botao_sair):

            if botao.collidepoint(posicao_mouse):

                efeito = pygame.Surface(
                    botao.size,
                    pygame.SRCALPHA
                )

                efeito.fill((0, 0, 0, 120))
                tela.blit(efeito, botao.topleft)

        texto_jogar = fonte_botao.render(
            "Jogar",
            True,
            (255, 255, 255)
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
            texto_sair,
            texto_sair.get_rect(center=botao_sair.center)
        )

    # Tela do jogo
    elif tela_atual == "jogar":

        hud.atualizar(eventos)

        if hud.slot_selecionado < len(personagem.inventario.slots):
            item_selecionado = personagem.inventario.slots[hud.slot_selecionado].item
        else:
            item_selecionado = None

        personagem.item_equipado = item_selecionado

        if personagem.vivo and not game_over and not inventario_aberto:
            personagem.atualizar()

        if personagem.vida <= 0:

            personagem.vida = 0
            personagem.vivo = False
            game_over = True
            inventario_aberto = False

        camera.atualizar()

        mapa.desenhar()

        # Arma no chão
        if arma_chao is not None:

            arma_chao.desenhar_chao(tela, camera)

            if (
                personagem.vivo
                and not game_over
                and arma_chao.esta_perto(personagem)
            ):

                aviso = fonte_pegar.render(
                    f"E - Pegar {arma_chao.nome}",
                    True,
                    (255, 255, 255)
                )

                x_aviso = arma_chao.retangulo.centerx - camera.camera_x
                y_aviso = arma_chao.retangulo.top - camera.camera_y - 18

                tela.blit(
                    aviso,
                    aviso.get_rect(center=(x_aviso, y_aviso))
                )

        # Itens no chão
        for item in itens_mapa:

            if not item.coletado:

                item.desenhar()

                if personagem.retangulo.colliderect(item.retangulo):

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

        # Ataque do personagem contra os zumbis
        if personagem.vivo and not game_over:

            for zumbi in zumbis:

                if zumbi.vivo and personagem.area_ataque is not None:

                    if personagem.area_ataque.colliderect(zumbi.retangulo):

                        if pygame.time.get_ticks() - personagem.ultimo_ataque >= 500:

                            personagem.ultimo_ataque = pygame.time.get_ticks()
                            zumbi.vida -= 500

                        if zumbi.vida <= 0:

                            zumbi.vida = 0
                            zumbi.vivo = False

        # Contagem de zumbis vivos
        zumbis_vivos = 0

        for zumbi in zumbis:

            if zumbi.vivo:
                zumbis_vivos += 1

        # Criação de novos zumbis
        tempo = pygame.time.get_ticks()

        if (
            not game_over
            and personagem.vivo
            and zumbis_vivos < max_zumbis
            and tempo - ultimo_spawn > inter_spawn
        ):

            posicao_spawn_aleat = random.choice(posicoes_spawn)

            zumbi = Zumbi(
                tela,
                mapa,
                posicao_spawn_aleat[0],
                posicao_spawn_aleat[1]
            )

            zumbis.append(zumbi)
            zumbi.seguir(personagem)

            ultimo_spawn = tempo

        # Atualização e desenho dos zumbis
        for zumbi in zumbis:

            zumbi.outros_zumbis = zumbis

            if personagem.vivo and not game_over and zumbi.vivo:
                zumbi.atualizar()

            if zumbi.vivo:
                zumbi.desenhar()

        # Atualização dos projéteis
        projeteis_remover = []

        for projetil in projeteis:

            projetil.atualizar()

            if (
                projetil.retangulo.left > largura_mapa
                or projetil.retangulo.right < 0
                or projetil.retangulo.bottom < 0
                or projetil.retangulo.top > altura_mapa
            ):

                projeteis_remover.append(projetil)
                continue

            if mapa.pode_andar(projetil.retangulo) is False:

                projeteis_remover.append(projetil)
                continue

            projetil.desenhar(camera)

            for zumbi in zumbis:

                if zumbi.vivo and projetil.retangulo.colliderect(zumbi.retangulo):

                    zumbi.vida -= 25
                    projeteis_remover.append(projetil)

                    if zumbi.vida <= 0:
                        zumbi.vivo = False

                    break

        for projetil in projeteis_remover:
            projeteis.remove(projetil)

        # HUD
        if personagem.vivo and not game_over:

            hud.desenhar(
                tela,
                personagem.vida,
                personagem.vida_maxima,
                personagem.inventario.slots,
                personagem.arma
            )

        # Inventário aberto
        if inventario_aberto and personagem.vivo and not game_over:
            personagem.inventario.desenhar(tela, personagem.arma)
            if personagem.inventario.slot_arrastado is not None:
                pos_mouse = pygame.mouse.get_pos()
                retangulo_centralizado = personagem.arma.icone.get_rect(center=pos_mouse)
                tela.blit(personagem.arma.icone, retangulo_centralizado)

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
pygame.quit()
