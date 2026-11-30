import os

import pygame

from codigo.inventario import Inventario


class Personagem:
    # Ajustes do taco: 18 de dano e 1,4 s entre golpes.
    DANO_TACO = 18
    INTERVALO_TACO_MS = 1400

    DANO_MARRETA = 45
    INTERVALO_MARRETA_MS = 2000
    DURACAO_ANIMACAO_MARRETA_MS = 420

    def __init__(self, tela, mapa):
        self.tela = tela
        self.mapa = mapa
        self.direcao = "direita"
        self.vivo = True
        self.item_equipado = None
        self.area_ataque = None
        self.ultimo_ataque = -max(
            self.INTERVALO_MARRETA_MS,
            self.INTERVALO_TACO_MS
        )
        self.atacando = False
        self.vida_maxima = 100
        self.vida = self.vida_maxima
        self.velocidade = 3
        self.inventario = Inventario()
        self.arma = None
        self.tamanho_imagem = (45, 75)
        self.spritesheet_pistola = pygame.image.load('imagens/personagem/zoio arma1.png').convert_alpha()

        self.pistola_parado_baixo = self.spritesheet_pistola.subsurface((350, 10, 200, 355))
        self.pistola_parado_direita = self.spritesheet_pistola.subsurface((760,10,200,355))
        self.pistola_parado_esquerda = self.spritesheet_pistola.subsurface((970,10,200,355))
        self.pistola_parado_cima = self.spritesheet_pistola.subsurface((570,10,200,355))

        self.pistola_andando_direita_1 = self.spritesheet_pistola.subsurface((730, 370, 195, 270))
        self.pistola_andando_direita_2 = self.spritesheet_pistola.subsurface((1090, 370, 167, 270))

        self.pistola_andando_esquerda_1 = pygame.image.load('imagens/personagem/pistola_andando_esquerda_1_38x74.png').convert_alpha()
        self.pistola_andando_esquerda_2 = pygame.image.load('imagens/personagem/pistola_andando_esquerda_2_38x74.png').convert_alpha()

        self.pistola_andando_cima_1 = pygame.image.load('imagens/personagem/pistola_andando_cima_1_38x74_ajustada.png').convert_alpha()
        self.pistola_andando_cima_2 = pygame.image.load('imagens/personagem/pistola_andando_cima_2_38x74_ajustada.png').convert_alpha()

        self.pistola_andando_baixo_1 = pygame.image.load('imagens/personagem/frame2_38x74.png').convert_alpha()
        self.pistola_andando_baixo_2 = pygame.image.load('imagens/personagem/frame4_38x74.png').convert_alpha()

        self.pistola_parado_baixo_redimensionado = pygame.transform.scale(self.pistola_parado_baixo, self.tamanho_imagem)
        self.pistola_parado_direita_redimensionado = pygame.transform.scale(self.pistola_parado_direita, self.tamanho_imagem)
        self.pistola_parado_esquerda_redimensionado = pygame.transform.scale(self.pistola_parado_esquerda, self.tamanho_imagem)
        self.pistola_parado_cima_redimensionado = pygame.transform.scale(self.pistola_parado_cima , self.tamanho_imagem)
        self.retangulo = pygame.Rect(45, 45, 45, 70 )

        self.pistola_andando_direita_1_redimensionado = pygame.transform.scale(self.pistola_andando_direita_1 , self.tamanho_imagem)
        self.pistola_andando_direita_2_redimensionado = pygame.transform.scale(self.pistola_andando_direita_2, self.tamanho_imagem)

        self.indice_imagem = 0
        self.tempo_anterior = pygame.time.get_ticks()
        self.esta_andando = False
        self.velocidade_animacao = 85
        self.indice_animacao = 0
        self.ultimo_frame = pygame.time.get_ticks()
        self.armas_disponiveis = {}
        self.municoes = {}
        self.kits_medicos = 0

        pasta_sprites = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "imagens", "personagem"
        )

        sprites_parado = {
            "baixo": "zoio parado puto-1.png",
            "esquerda": "zoio parado puto-2.png",
            "direita": "zoio parado puto-3.png",
            "cima": "zoio parado puto-4.png",
        }

        sprites_andando = {
            "baixo": "zoio andando puto-1.png",
            "cima": "zoio andando puto-2.png",
            "esquerda": "zoio andando puto-3.png",
            "direita": "zoio andando puto-4.png",
        }

        self.imagens_parado = {
            direcao: self.carregar_sprite(pasta_sprites, nome)
            for direcao, nome in sprites_parado.items()
        }

        self.imagens_andando = {
            direcao: self.carregar_sprite(pasta_sprites, nome)
            for direcao, nome in sprites_andando.items()
        }

        # A mesma aparência do Zoio original, agora com o fuzil nas mãos.
        # Sprite sheet limpa: 4 linhas (baixo/esquerda/direita/cima), 4 colunas.
        folha_fuzil = pygame.image.load(
            os.path.join(pasta_sprites, "zoio_fuzil_4x4.png")
        ).convert_alpha()
        # A arte 128x128 possui margens transparentes; 80x80 deixa o corpo
        # do Zoio com a mesma altura aparente dos sprites originais (38x74).
        self.tamanho_sprite_fuzil = (80, 75)
        self.frames_fuzil = {}
        for linha, direcao in enumerate(("baixo", "esquerda", "direita", "cima")):
            self.frames_fuzil[direcao] = [
                pygame.transform.scale(
                    folha_fuzil.subsurface((coluna*128, linha*128, 128, 128)),
                    self.tamanho_sprite_fuzil
                )
                for coluna in range(4)
            ]

        # 4 linhas (baixo, esquerda, direita, cima), 4 frames por linha.
        # Canvas 96 x 96 preserva os ~74 px de altura do Zoio original.
        self.frames_taco = {}
        for tipo, nome in (("andando", "zoio_taco_andando_4x4.png"),
                           ("parado", "zoio_taco_parado_4x4.png"),
                           ("ataque", "zoio_taco_ataque_4x4.png")):
            folha = pygame.image.load(os.path.join(pasta_sprites, nome)).convert_alpha()
            self.frames_taco[tipo] = {
                direcao: [folha.subsurface((coluna * 96, linha * 96, 96, 96)).copy()
                          for coluna in range(4)]
                for linha, direcao in enumerate(("baixo", "esquerda", "direita", "cima"))
            }
        self.DURACAO_ANIMACAO_TACO_MS = 360

        self.angulos_animacao = [0, 1, 1, 1, 0, -1, -1, -1]
        self.alturas_animacao = [0, 1, 2, 1, 0, 1, 2, 1]
        self.lados_animacao = [0, 1, 1, 0, 0, -1, -1, 0]

        self.frames_pistola_andando_direita = [self.pistola_andando_direita_1_redimensionado, self.pistola_andando_direita_2_redimensionado]
        self.frames_pistola_andando_esquerda = [self.pistola_andando_esquerda_1, self.pistola_andando_esquerda_2]
        self.frames_pistola_andando_cima = [self.pistola_andando_cima_1, self.pistola_andando_cima_2]
        self.frames_pistola_andando_baixo = [self.pistola_andando_baixo_1, self.pistola_andando_baixo_2]

        self.frames_andando = {
            direcao: [
                pygame.transform.rotate(imagem, angulo)
                for angulo in self.angulos_animacao
            ]
            for direcao, imagem in self.imagens_andando.items()
        }
        # ===== ZOIO COM MARRETA: 4x4 (512x512, 128x128 por quadro) =====
        # Este recorte evita partes cortadas ou quadros fora da grade.
        caminho_marreta = os.path.join(pasta_sprites, "zoio_marreta_4x4.png")
        folha_marreta = pygame.image.load(caminho_marreta).convert_alpha()
        largura_folha, altura_folha = folha_marreta.get_size()
        if (largura_folha, altura_folha) != (512, 512):
            raise ValueError(
                f"Sprite da marreta com tamanho inesperado: "
                f"{largura_folha}x{altura_folha}. "
                "Substitua pela imagem 512x512 fornecida junto com este arquivo. "
                f"Caminho: {caminho_marreta}"
            )

        self.frames_marreta = {}
        for linha, direcao in enumerate(("baixo", "esquerda", "direita", "cima")):
            frames = []
            for coluna in range(4):
                quadro = folha_marreta.subsurface(
                    pygame.Rect(coluna * 128, linha * 128, 128, 128)
                ).copy()
                # Canvas 110x110, com personagem aparente com cerca de 72 px.
                quadro = pygame.transform.scale(quadro, (80, 80))
                frames.append(quadro)
            self.frames_marreta[direcao] = frames

        #print(f"[MARRETA CORRIGIDA] 16 quadros carregados: {caminho_marreta}")
        #print(f"[PERSONAGEM] Arquivo executado: {__file__}")

        caminho_smg = os.path.join(
            pasta_sprites,
            "zoio_submetralhadora_4x4.png",
        )
        folha_smg = pygame.image.load(
            caminho_smg,
        ).convert_alpha()

        largura, altura = folha_smg.get_size()

        largura_frame = largura // 4
        altura_frame = altura // 4

        self.frames_submetralhadora = {}

        direcoes = (
            "baixo", "esquerda", "direita", "cima",
        )
        for linha, direcao in enumerate(direcoes):
            frames = []
            for coluna in range(4):
                area = pygame.Rect(
                    coluna * largura_frame,
                    linha * altura_frame,
                    largura_frame,
                    altura_frame,
                )
                quadro = folha_smg.subsurface(area).copy()

                quadro = pygame.transform.scale(
                    quadro,
                    (80,80)
                )

                frames.append(quadro)

                self.frames_submetralhadora[direcao] = frames
                #print("[SMG] 16 sprites carregadas com sucesso!")
        caminho_doze = os.path.join(
            pasta_sprites,
            "zoio_doze_4x4.png",
        )
        folha_doze = pygame.image.load(
            caminho_doze
        ).convert_alpha()

        # Padroniza a folha em 512x512
        # para evitar erros de recorte
        folha_doze = pygame.transform.scale(
            folha_doze,
            (512, 512)
        )

        self.frames_doze = {}

        direcoes = (
            "baixo",
            "esquerda",
            "direita",
            "cima"
        )

        for linha, direcao in enumerate(direcoes):

            frames = []

            for coluna in range(4):
                # Cada quadro tem 128x128
                area = pygame.Rect(
                    coluna * 128,
                    linha * 128,
                    128,
                    128
                )

                quadro = folha_doze.subsurface(
                    area
                ).copy()

                # Redimensiona para o jogo
                quadro = pygame.transform.scale(
                    quadro,
                    (80, 80)
                )

                frames.append(quadro)

            self.frames_doze[direcao] = frames

    def carregar_sprite(self, pasta, nome):
        imagem = pygame.image.load(
            os.path.join(pasta, nome)
        ).convert_alpha()

        return pygame.transform.scale(
            imagem, self.tamanho_imagem
        )

    def atualizar(self, permitir_ataque=True):

        teclas = pygame.key.get_pressed()

        movimento_x = 0
        movimento_y = 0

        if teclas[pygame.K_a]:
            movimento_x -= self.velocidade

        if teclas[pygame.K_d]:
            movimento_x += self.velocidade

        if teclas[pygame.K_w]:
            movimento_y -= self.velocidade

        if teclas[pygame.K_s]:
            movimento_y += self.velocidade

        if movimento_x < 0:
            self.direcao = "esquerda"
        elif movimento_x > 0:
            self.direcao = "direita"
        elif movimento_y < 0:
            self.direcao = "cima"
        elif movimento_y > 0:
            self.direcao = "baixo"

        if movimento_x != 0 and movimento_y != 0:
            velocidade_diagonal = ((self.velocidade ** 2) / 2) ** 0.5
            fator = velocidade_diagonal / self.velocidade

            movimento_x = movimento_x * fator
            movimento_y = movimento_y * fator

        posicao_anterior = self.retangulo.topleft
        novo_retangulo = self.retangulo.copy()
        novo_retangulo.x += movimento_x

        if self.mapa.pode_andar(novo_retangulo):
            self.retangulo.x = novo_retangulo.x

        novo_retangulo = self.retangulo.copy()
        novo_retangulo.y += movimento_y

        if self.mapa.pode_andar(novo_retangulo):
            self.retangulo.y = novo_retangulo.y

        self.esta_andando = (self.retangulo.topleft != posicao_anterior)

        tempo_atual = pygame.time.get_ticks()


        if self.esta_andando:
            if tempo_atual - self.ultimo_frame >= self.velocidade_animacao:
                self.indice_animacao = (self.indice_animacao + 1) % len(self.angulos_animacao)
                self.ultimo_frame = tempo_atual
        else:
            self.indice_animacao = 0
            self.ultimo_frame = tempo_atual

        # Um unico acerto por golpe (nao a cada frame).
        # Segurar o mouse permite atacar novamente apenas apos 1,4 s.
        # O tempo e consumido mesmo quando o ataque nao acerta um zumbi.
        self.atacando = False
        self.area_ataque = None
        intervalo_ataque = (
            self.INTERVALO_MARRETA_MS
            if self.item_equipado == "marreta"
            else self.INTERVALO_TACO_MS
        )
        if (permitir_ataque and self.item_equipado in ("taco", "marreta")
                and pygame.mouse.get_pressed()[0]
                and tempo_atual - self.ultimo_ataque >= intervalo_ataque):
            self.ultimo_ataque = tempo_atual
            self.atacando = True
            # Direciona o golpe para o mouse e atinge somente a frente do Zoio.
            mx, my = pygame.mouse.get_pos()
            centro_tela = (self.retangulo.centerx - self.mapa.camera.camera_x,
                           self.retangulo.centery - self.mapa.camera.camera_y)
            dx, dy = mx - centro_tela[0], my - centro_tela[1]
            if abs(dx) > abs(dy):
                self.direcao = "direita" if dx > 0 else "esquerda"
            elif abs(dy) > 0:
                self.direcao = "baixo" if dy > 0 else "cima"
            cx, cy = self.retangulo.center
            self.area_ataque = {
                "direita": pygame.Rect(cx, cy - 26, 55, 52),
                "esquerda": pygame.Rect(cx - 55, cy - 26, 55, 52),
                "cima": pygame.Rect(cx - 28, cy - 56, 56, 56),
                "baixo": pygame.Rect(cx - 28, cy, 56, 56),
            }[self.direcao]


    def desenhar(self):

        if self.esta_andando:
            imagem = self.frames_andando[self.direcao][self.indice_animacao]
        else:
            imagem = self.imagens_parado[self.direcao]

        if self.item_equipado == "taco":
            decorrido = pygame.time.get_ticks() - self.ultimo_ataque
            if 0 <= decorrido < self.DURACAO_ANIMACAO_TACO_MS:
                frame_ataque = min(3, decorrido * 4 // self.DURACAO_ANIMACAO_TACO_MS)
                imagem = self.frames_taco["ataque"][self.direcao][frame_ataque]
            elif self.esta_andando:
                imagem = self.frames_taco["andando"][self.direcao][self.indice_animacao % 4]
            else:
                imagem = self.frames_taco["parado"][self.direcao][0]

        elif self.item_equipado == "marreta":
            decorrido = pygame.time.get_ticks() - self.ultimo_ataque
            if 0 <= decorrido < self.DURACAO_ANIMACAO_MARRETA_MS:
                etapa = min(3, decorrido * 4 // self.DURACAO_ANIMACAO_MARRETA_MS)
                imagem = self.frames_marreta[self.direcao][etapa]
                # Pequeno movimento do corpo durante o golpe.
                imagem = pygame.transform.rotate(imagem, (0, -4, 5, 0)[etapa])
            elif self.esta_andando:
                imagem = self.frames_marreta[self.direcao][self.indice_animacao % 4]
            else:
                imagem = self.frames_marreta[self.direcao][0]

        elif self.item_equipado =="Submetralhadora":
            if self.esta_andando:
                indice = self.indice_animacao % 4
            else:
                indice = 0
            imagem = self.frames_submetralhadora[
                self.direcao
            ][indice]

        elif self.item_equipado == "Doze":
            if self.esta_andando:
                indice = self.indice_animacao % 4
            else:
                indice = 0
            imagem = self.frames_doze[
                self.direcao
            ][indice]


        elif self.item_equipado == "Fuzil":
            indice = self.indice_animacao % 4 if self.esta_andando else 0
            imagem = self.frames_fuzil[self.direcao][indice]

        elif self.item_equipado == "Pistola" and self.direcao == "baixo":
            imagem = self.pistola_parado_baixo_redimensionado
            if self.esta_andando and self.item_equipado == "Pistola" and self.direcao == "baixo":
                imagem = self.frames_pistola_andando_baixo[self.indice_animacao % 2]

        elif self.item_equipado == "Pistola" and self.direcao == "direita":
            imagem = self.pistola_parado_direita_redimensionado
            if self.esta_andando and self.item_equipado == "Pistola" and self.direcao == "direita":
                imagem = self.frames_pistola_andando_direita[self.indice_animacao % 2]

        elif self.item_equipado == "Pistola" and self.direcao == "esquerda":
            imagem = self.pistola_parado_esquerda_redimensionado
            if self.esta_andando and self.item_equipado == "Pistola" and self.direcao == "esquerda":
                imagem = self.frames_pistola_andando_esquerda[self.indice_animacao % 2]

        elif self.item_equipado == "Pistola" and self.direcao == "cima":
            imagem = self.pistola_parado_cima_redimensionado
            if self.esta_andando and self.item_equipado == "Pistola" and self.direcao == "cima":
                imagem = self.frames_pistola_andando_cima[self.indice_animacao % 2]




        posicao_x = (
            self.retangulo.centerx
            - imagem.get_width() // 2
            - self.mapa.camera.camera_x
        )

        posicao_y = (
                self.retangulo.bottom
                - imagem.get_height()
                - self.mapa.camera.camera_y
        )

        if self.esta_andando:
            posicao_y -= self.alturas_animacao[self.indice_animacao]
            posicao_x += self.lados_animacao[self.indice_animacao]

        self.tela.blit(imagem, (posicao_x, posicao_y))
        # Armas adicionais ao catálogo, sem sprites próprios, aparecem
        # como um pequeno ícone na mão. A Pistola conserva sua animação original.
        if (self.arma is not None and self.item_equipado == self.arma.nome
                and self.arma.nome not in ('Pistola', 'Fuzil', 'marreta', 'Submetralhadora', 'Doze')):
            icone = self.arma.icone
            x_icone = posicao_x + imagem.get_width() // 2
            y_icone = posicao_y + imagem.get_height() // 2
            if self.direcao == 'esquerda':
                x_icone -= icone.get_width()
            self.tela.blit(icone, (x_icone, y_icone))

        retangulo_tela = self.retangulo.copy()

        retangulo_tela.x -= self.mapa.camera.camera_x
        retangulo_tela.y -= self.mapa.camera.camera_y
