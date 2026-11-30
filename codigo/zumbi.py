import heapq
import os
from typing import ClassVar

import pygame

PASTA_JOGO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_SPRITES = os.path.join(PASTA_JOGO, "imagens", "personagem")


def achar_imagem(nome_arquivo):
    caminho = os.path.join(PASTA_SPRITES, nome_arquivo)

    if os.path.isfile(caminho):
        return caminho

    for pasta, _, arquivos in os.walk(PASTA_JOGO):
        for arquivo in arquivos:
            if arquivo.lower() == nome_arquivo.lower():
                return os.path.join(pasta, arquivo)

    raise FileNotFoundError(
        f"Nao encontrei '{nome_arquivo}' na pasta '{PASTA_JOGO}'."
    )


def extrair_frame(folha, coluna, linha, colunas, linhas):
    esquerda = coluna * folha.get_width() // colunas
    direita = (coluna + 1) * folha.get_width() // colunas
    topo = linha * folha.get_height() // linhas
    base = (linha + 1) * folha.get_height() // linhas

    return folha.subsurface(
        pygame.Rect(esquerda, topo, direita - esquerda, base - topo)
    ).copy()


def preparar_frames(frames, tamanho, altura_visual=70):
    """Normaliza o tamanho APARENTE da sprite, inclusive se a sheet tiver
    resolucoes/margens diferentes entre parado e andando.

    A origem usa alpha muito baixo em partes quase invisiveis. Um limite de
    120 ignora esses rastros para recortar o corpo de verdade.
    """
    resultado = []
    for frame in frames:
        caixa = frame.get_bounding_rect(min_alpha=120)
        if caixa.width == 0 or caixa.height == 0:
            raise ValueError('Frame vazio na spritesheet do zumbi.')

        corpo = frame.subsurface(caixa).copy()
        escala = min(
            altura_visual / caixa.height,
            (tamanho[0] - 6) / caixa.width,
        )
        largura = max(1, round(caixa.width * escala))
        altura = max(1, round(caixa.height * escala))
        corpo = pygame.transform.scale(corpo, (largura, altura))

        superficie = pygame.Surface(tamanho, pygame.SRCALPHA)
        posicao = corpo.get_rect(midbottom=(tamanho[0] // 2, tamanho[1] - 2))
        superficie.blit(corpo, posicao)
        resultado.append(superficie)

    return resultado

TIPOS_ZUMBIS = {
    "comum":{
        "vida": 100,
        "velocidade": 1.6,
        "dano": 8,
        "cor": (60, 160, 60),
    },

    "corredor": {
        "vida": 60,
        "velocidade": 2.8,
        "dano": 5,
        "cor": (220, 180, 40),
    },

    "tanque": {
        "vida": 300,
        "velocidade": 1.3,
        "dano": 18,
        "cor": (110, 60, 60),
    },
}


class Zumbi:
    # Ambos (parado / andando) usam ~70 px visiveis na tela.
    TAMANHO_SPRITE = (76, 80)
    # Colisao com terreno e outros zumbis fica NOS PES, para passar por portas.
    TAMANHO_COLISAO = (30, 55)
    # Area de dano acompanha o corpo inteiro (cabeca ate os pes).
    TAMANHO_HITBOX_CORPO = (40, 70)
    INTERVALO_ANIMACAO = 150
    TEMPO_ATORDOAMENTO_TACO_MS = 1200
    _sprites_andando: ClassVar[dict] = {}
    _sprites_parado: ClassVar[dict] = {}
    tipo = "comum"

    def __init__(self, tela, mapa, x, y, tipo="comum"):
        self.tela = tela
        self.mapa = mapa
        self.retangulo = pygame.Rect((x, y), self.TAMANHO_COLISAO)

        # O tipo define vida, velocidade e dano sem substituir a IA existente.
        self.tipo = tipo if tipo in TIPOS_ZUMBIS else "comum"
        dados = TIPOS_ZUMBIS[self.tipo]
        self.vida_base = dados["vida"]
        self.dano_base = dados["dano"]
        self.vida = self.vida_maxima = self.vida_base
        self.vivo = True
        self.dano = self.dano_base
        self.cor = dados["cor"]
        self.velocidade = dados["velocidade"]
        self.ultimo_ataque = 0
        self.atordoado_ate = 0  # Em milissegundos (get_ticks)
        self.velocidade_zumbi = self.velocidade
        # Guarda fractions of a pixel for slow/fast zombie movement.
        self._resto_mov_x = 0.0
        self._resto_mov_y = 0.0
        self._imagem_original_cor = None
        self._imagem_colorida = None
        self.seguir_personagem = None
        self.outros_zumbis = []
        self._rota = []
        self._rota_destino = None
        self._ultima_busca = 0

        self.carregar_sprites(self.tipo)
        self.sprites_andando = self._sprites_andando[self.tipo]
        self.sprites_parado = self._sprites_parado[self.tipo]
        self.direcao = "baixo"
        self.andando = False
        self.frame_atual = 0
        self.ultimo_frame = pygame.time.get_ticks()
        self.imagem = self.sprites_parado[self.direcao]


    @classmethod
    def carregar_sprites(cls, tipo):
        # Carrega as sprites apenas uma vez, mesmo com varios zumbis.
        if tipo in cls._sprites_andando:
            return

        arquivos ={
            "comum": (
                "zumbi_andando.png",
                "zumbi_parado.png"
            ),
            "corredor": (
                "zumbi_corredor_andando.png",
                "zumbi_corredor_parado.png"
            ),
            "tanque": (
                "zumbi_tanque_andando.png",
                "zumbi_tanque_parado.png"
            ),
        }

        nome_andando, nome_parado = arquivos[tipo]

        folha_andando = pygame.image.load(
            achar_imagem(nome_andando)
        ).convert_alpha()

        folha_parado = pygame.image.load(
            achar_imagem(nome_parado)
        ).convert_alpha()

        linhas_andando = {
            "baixo": 0,
            "cima": 1,
            "esquerda": 2,
            "direita": 3,
        }

        posicoes_parado = {
            "baixo": (0,0),
            "cima": (1,0),
            "esquerda": (0,1),
            "direita": (1,1),
        }

        originais_andando = []
        direcoes_andando = []

        for direcao, linha in linhas_andando.items():
            for coluna in range(4):
                frame = extrair_frame(
                    folha_andando, coluna, linha, 4, 4
                )
                originais_andando.append(frame)
                direcoes_andando.append(direcao)

        originais_parado = []
        direcoes_parado = []

        for direcao, (coluna, linha) in posicoes_parado.items():
            frame = extrair_frame(
                folha_parado, coluna, linha, 2, 2
            )
            originais_parado.append(frame)
            direcoes_parado.append(direcao)

        frames_andando = preparar_frames(
            originais_andando, cls.TAMANHO_SPRITE
        )
        frames_parado = preparar_frames(
            originais_parado, cls.TAMANHO_SPRITE
        )

        andando = {
            "baixo": [],
            "cima": [],
            "esquerda": [],
            "direita": [],
        }

        parado = {}

        for direcao, frame in zip(
            direcoes_andando, frames_andando
        ):
            andando[direcao].append(frame)

        for direcao, frame in zip(
                direcoes_parado, frames_parado
        ):
            parado[direcao] = frame

        cls._sprites_andando[tipo] = andando
        cls._sprites_parado[tipo] = parado

    def atualizar_animacao(self, dx, dy):
        agora = pygame.time.get_ticks()
        estava_andando = self.andando
        direcao_anterior = self.direcao
        self.andando = dx != 0 or dy != 0

        if not self.andando:
            self.frame_atual = 0
            self.ultimo_frame = agora
            self.imagem = self.sprites_parado[self.direcao]
            return

        if abs(dx) > abs(dy):
            self.direcao = "direita" if dx > 0 else "esquerda"
        elif abs(dy) > abs(dx):
            self.direcao = "baixo" if dy > 0 else "cima"
        elif self.direcao in ("esquerda", "direita"):
            self.direcao = "direita" if dx > 0 else "esquerda"
        else:
            self.direcao = "baixo" if dy > 0 else "cima"

        frames = self.sprites_andando[self.direcao]
        if not estava_andando or self.direcao != direcao_anterior:
            self.frame_atual = 0
            self.ultimo_frame = agora
        else:
            passos = (agora - self.ultimo_frame) // self.INTERVALO_ANIMACAO
            if passos > 0:
                self.frame_atual = (self.frame_atual + passos) % len(frames)
                self.ultimo_frame += passos * self.INTERVALO_ANIMACAO

        self.imagem = frames[self.frame_atual]

    @property
    def hitbox_corpo(self):
        """Hitbox para tiros e ataques: cobre o zumbi visualmente inteiro.

        self.retangulo continua sendo a hitbox FISICA, na base dos pes.
        Separar as duas evita bloquear a passagem em corredores e portas.
        """
        largura, altura = self.TAMANHO_HITBOX_CORPO
        return pygame.Rect(
            self.retangulo.centerx - largura // 2,
            self.retangulo.bottom - altura,
            largura,
            altura,
        )

    def desenhar(self):
        if not self.vivo:
            return

        posicao = self.imagem.get_rect(midbottom=self.retangulo.midbottom)
        camera_x = round(self.mapa.camera.camera_x)
        camera_y = round(self.mapa.camera.camera_y)
        posicao.x -= camera_x
        posicao.y -= camera_y
        # Os tres tipos compartilham as sprites originais. O corredor ganha
        # tom amarelo, e o tanque avermelhado, sem mudar hitbox ou animacao.
        imagem = self.imagem
        if self.tipo != "comum":
            if self._imagem_original_cor is not imagem:
                colorida = imagem.copy()
                adicional = (75, 45, 0) if self.tipo == "corredor" else (85, 0, 35)
                colorida.fill(adicional, special_flags=pygame.BLEND_RGB_ADD)
                self._imagem_original_cor = imagem
                self._imagem_colorida = colorida
            imagem = self._imagem_colorida
        self.tela.blit(self.imagem, posicao)
        # Indicador visual sutil de atordoamento (sem bloquear desenho ou hitbox).
        if pygame.time.get_ticks() < self.atordoado_ate:
            x = posicao.centerx
            y = posicao.top + 4
            for off in (-11, 0, 11):
                pygame.draw.circle(self.tela, (245, 215, 85), (x + off, y - 6 + abs(off)//4), 3)


        # Aperte C (tecla ja existente no jogo) para ver as duas hitboxes.
        if getattr(self.mapa, 'mostrar_colisoes', False):
            corpo = self.hitbox_corpo.move(-camera_x, -camera_y)
            pes = self.retangulo.move(-camera_x, -camera_y)
            pygame.draw.rect(self.tela, (245, 80, 75), corpo, 2)   # Dano
            pygame.draw.rect(self.tela, (80, 220, 135), pes, 2)  # Parede

    def atordoar(self, duracao_ms=None):
        """Pausa movimento e ataque sem alterar a hitbox do zumbi."""
        if not self.vivo:
            return
        if duracao_ms is None:
            duracao_ms = self.TEMPO_ATORDOAMENTO_TACO_MS
        self.atordoado_ate = max(
            self.atordoado_ate,
            pygame.time.get_ticks() + max(0, int(duracao_ms))
        )
        self.velocidade_zumbi = 0
        self.atualizar_animacao(0, 0)

    def atualizar(self):
        if self.vida <= 0:
            self.vida = 0
            self.vivo = False

        if not self.vivo:
            return

        # O zumbi nao anda, nao procura caminho e nao causa dano atordoado.
        if pygame.time.get_ticks() < self.atordoado_ate:
            self.velocidade_zumbi = 0
            self.atualizar_animacao(0, 0)
            return

        if self.seguir_personagem is None or not self.seguir_personagem.vivo:
            self.atualizar_animacao(0, 0)
            return

        x_anterior = self.retangulo.x
        y_anterior = self.retangulo.y

        # O ataque ocorre somente quando as hitboxes se encostam.
        if self.retangulo.colliderect(self.seguir_personagem.retangulo):
            self.velocidade_zumbi = 0
            tempo_atual = pygame.time.get_ticks()
            if tempo_atual - self.ultimo_ataque >= 1000:
                personagem = self.seguir_personagem
                personagem.vida = max(0, personagem.vida - self.dano)
                self.ultimo_ataque = tempo_atual
                if personagem.vida <= 0:
                    personagem.vivo = False
        else:
            self.velocidade_zumbi = self.velocidade
            self.mover()

        # Calcula o movimento real, inclusive se outro zumbi o bloqueou.
        dx = self.retangulo.x - x_anterior
        dy = self.retangulo.y - y_anterior
        self.atualizar_animacao(dx, dy)

    def mover(self):
        """A* local (não varre as 384x224 células do mundo)."""
        t=self.mapa.tamanho_tile
        inicio=(self.retangulo.centerx//t,self.retangulo.centery//t)
        destino=(self.seguir_personagem.retangulo.centerx//t,
                 self.seguir_personagem.retangulo.centery//t)
        agora=pygame.time.get_ticks()
        if inicio!=destino and (self._rota_destino!=destino or
                               agora-self._ultima_busca>=700):
            self._rota=self.criar_rota(inicio,destino)
            self._rota_destino=destino
            self._ultima_busca=agora

        if inicio==destino:
            alvo=self.seguir_personagem.retangulo.center
        elif self._rota:
            while self._rota and self._rota[0]==inicio:
                self._rota.pop(0)
            if not self._rota:return
            tx,ty=self._rota[0]
            alvo=(tx*t+t//2,ty*t+t//2)
        else:
            return

        dx=alvo[0]-self.retangulo.centerx
        dy=alvo[1]-self.retangulo.centery
        if dx:
            # Rect usa pixels inteiros; os restos mantem velocidades como 1.3.
            passo = max(-self.velocidade_zumbi, min(self.velocidade_zumbi, dx))
            self._resto_mov_x += passo
            deslocamento = int(self._resto_mov_x)
            if deslocamento:
                novo = self.retangulo.copy()
                novo.x += deslocamento
                if self.pode_mover(novo):
                    self.retangulo.x = novo.x
                    self._resto_mov_x -= deslocamento
                else:
                    self._resto_mov_x = 0.0
        if dy:
            passo = max(-self.velocidade_zumbi, min(self.velocidade_zumbi, dy))
            self._resto_mov_y += passo
            deslocamento = int(self._resto_mov_y)
            if deslocamento:
                novo = self.retangulo.copy()
                novo.y += deslocamento
                if self.pode_mover(novo):
                    self.retangulo.y = novo.y
                    self._resto_mov_y -= deslocamento
                else:
                    self._resto_mov_y = 0.0

    def criar_rota(self,inicio,destino):
        # Não buscar caminhos de milhares de células para zumbis distantes.
        if abs(inicio[0]-destino[0])+abs(inicio[1]-destino[1])>22:
            return []
        fila=[(0,inicio)]
        custos={inicio:0}
        anteriores={}
        visitados=set()
        limite=230
        while fila and len(visitados)<limite:
            _,atual=heapq.heappop(fila)
            if atual in visitados:continue
            visitados.add(atual)
            if atual==destino:
                rota=[]
                while atual!=inicio:
                    rota.append(atual)
                    atual=anteriores[atual]
                rota.reverse()
                return rota
            x,y=atual
            for vizinho in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if not self.mapa.livre(*vizinho):continue
                custo=custos[atual]+1
                if custo>=custos.get(vizinho,float('inf')):continue
                custos[vizinho]=custo
                anteriores[vizinho]=atual
                heuristica=abs(vizinho[0]-destino[0])+abs(vizinho[1]-destino[1])
                heapq.heappush(fila,(custo+heuristica,vizinho))
        return []

    def pode_mover(self, novo_retangulo):
        if not self.mapa.pode_andar(novo_retangulo):
            return False

        for outro_zumbi in self.outros_zumbis:
            if outro_zumbi is self or not outro_zumbi.vivo:
                continue
            if novo_retangulo.colliderect(outro_zumbi.retangulo):
                return False
        return True

    def seguir(self, personagem):
        self.seguir_personagem = personagem
