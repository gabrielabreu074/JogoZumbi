"""Minimapa real do mundo TMX: miniatura local e tela inteira com a tecla M.

O arquivo mapa_geral.png e derivado dos 336 chunks TMX do proprio jogo.
As posicoes sao medidas em pixels de jogo (72 px por tile), nao pixels TMX.
"""
from pathlib import Path

import pygame


class Minimapa:
    def __init__(self, imagem_mundo):
        self.mundo = pygame.image.load(str(Path(imagem_mundo))).convert()
        self.fonte = pygame.font.Font(None, 23)
        self.fonte_grande = pygame.font.Font(None, 36)
        self._imagem_escalada = None
        self._tamanho_escalado = None

    def _visao(self, mapa, personagem):
        """Dentro de casas, o ponto marca a porta no mundo exterior."""
        if mapa.dentro:
            return mapa.posicao_exterior or mapa.posicao_inicial
        return personagem.retangulo.center

    @staticmethod
    def _marcar(tela, ponto, area_destino, origem, tamanho_mundo, cor, raio):
        # origem e tamanho_mundo descrevem o recorte em pixels do jogo.
        px, py = ponto
        ox, oy = origem
        largura, altura = tamanho_mundo
        x = area_destino.x + (px - ox) * area_destino.w / largura
        y = area_destino.y + (py - oy) * area_destino.h / altura
        if not area_destino.collidepoint(x, y):
            return
        ponto_tela = (round(x), round(y))
        pygame.draw.circle(tela, (8, 15, 14), ponto_tela, raio + 2)
        pygame.draw.circle(tela, cor, ponto_tela, raio)

    def desenhar(self, tela, mapa, personagem, zumbis, completo=False):
        largura_mundo = mapa.largura_exterior
        altura_mundo = mapa.altura_exterior
        # Como mapa.largura e mapa.altura mudam em interiores, a visao sempre
        # usa as dimensoes do mundo exterior.
        posicao = self._visao(mapa, personagem)
        largura, altura = tela.get_size()

        if completo:
            tela.fill((12, 16, 22))
            area = pygame.Rect(28, 67, largura - 56, altura - 122)
            proporcao = min(area.w / self.mundo.get_width(),
                            area.h / self.mundo.get_height())
            tamanho = (max(1, int(self.mundo.get_width() * proporcao)),
                       max(1, int(self.mundo.get_height() * proporcao)))
            if self._tamanho_escalado != tamanho:
                self._imagem_escalada = pygame.transform.smoothscale(self.mundo, tamanho)
                self._tamanho_escalado = tamanho
            destino = self._imagem_escalada.get_rect(center=area.center)
            tela.blit(self._imagem_escalada, destino)
            origem = (0, 0)
            visivel = (largura_mundo, altura_mundo)
            titulo = self.fonte_grande.render('MAPA DO MUNDO', True, (242, 242, 232))
            tela.blit(titulo, (30, 18))
            instrucoes = self.fonte.render('M ou ESC: fechar  |  Verde: Zoio  |  Vermelho: zumbis',
                                          True, (216, 222, 219))
            tela.blit(instrucoes, (32, altura - 37))
        else:
            # Zoom local: 45x30 tiles, sempre centrado no jogador quando possivel.
            largura_visivel = min(45 * mapa.tamanho_tile, largura_mundo)
            altura_visivel = min(30 * mapa.tamanho_tile, altura_mundo)
            ox = max(0, min(largura_mundo - largura_visivel,
                            posicao[0] - largura_visivel / 2))
            oy = max(0, min(altura_mundo - altura_visivel,
                            posicao[1] - altura_visivel / 2))
            origem = (ox, oy)
            visivel = (largura_visivel, altura_visivel)
            src = pygame.Rect(
                round(ox / largura_mundo * self.mundo.get_width()),
                round(oy / altura_mundo * self.mundo.get_height()),
                max(1, round(largura_visivel / largura_mundo * self.mundo.get_width())),
                max(1, round(altura_visivel / altura_mundo * self.mundo.get_height()))
            )
            src.clamp_ip(self.mundo.get_rect())
            destino = pygame.Rect(20, 145, 238, 159)
            fundo = destino.inflate(12, 38)
            fundo.y -= 20
            pygame.draw.rect(tela, (14, 21, 27), fundo, border_radius=8)
            pygame.draw.rect(tela, (140, 153, 152), fundo, 1, border_radius=8)
            titulo = self.fonte.render('MINIMAPA   [M] Mapa', True, (237, 238, 226))
            tela.blit(titulo, (destino.x + 1, destino.y - 22))
            recorte = self.mundo.subsurface(src)
            tela.blit(pygame.transform.scale(recorte, destino.size), destino)

        pygame.draw.rect(tela, (213, 225, 215), destino, 2)
        # Nao revelar localizacoes falsas: dentro de predios os zumbis estao
        # em coordenadas do interior, nao nas coordenadas do mundo exterior.
        if not mapa.dentro:
            for zumbi in zumbis:
                if zumbi.vivo:
                    self._marcar(tela, zumbi.retangulo.center, destino,
                                 origem, visivel, (238, 86, 75), 4 if completo else 2)

        self._marcar(tela, posicao, destino, origem, visivel,
                     (84, 248, 111), 7 if completo else 5)
        if completo and mapa.dentro:
            texto = self.fonte.render('Voce esta dentro de um predio (marcador na entrada).',
                                      True, (242, 217, 145))
            tela.blit(texto, (35, 49))
