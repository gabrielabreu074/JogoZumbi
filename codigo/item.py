"""Itens no chao, agora com sprites individuais e animacao de coleta."""
import os
from pathlib import Path

import pygame

PASTA_ITENS = Path(__file__).resolve().parent.parent / 'imagens' / 'itens'

class Item:
    _taco_frames = None
    _kit_imagem = None
    _marreta_imagem = None

    def __init__(self, tela, mapa, nome, x, y):
        self.nome = nome
        self.retangulo = pygame.Rect(x, y, 20, 20)
        self.tela = tela
        self.mapa = mapa
        self.coletado = False

        if self.nome == "marreta" and Item._marreta_imagem is None:
            caminho = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "imagens",
                "itens",
                "marreta.png"
            )

            imagem = pygame.image.load(caminho).convert_alpha()

            Item._marreta_imagem = pygame.transform.scale(
                imagem, (48, 48)
            )

        if nome == 'taco' and Item._taco_frames is None:
            folha = pygame.image.load(str(PASTA_ITENS / 'taco_chao_6frames.png')).convert_alpha()
            Item._taco_frames = [folha.subsurface((i * 64, 0, 64, 64)).copy()
                                  for i in range(6)]
        if nome == 'medicamento' and Item._kit_imagem is None:
            Item._kit_imagem = pygame.image.load(str(PASTA_ITENS / 'kit_medico.png')).convert_alpha()

    def esta_perto(self, personagem, distancia=50):
        """Coleta pelo E sem exigir pisar exatamente sobre o objeto."""
        return self.retangulo.colliderect(personagem.retangulo.inflate(distancia, distancia))

    def desenhar(self):
        if self.coletado:
            return
        cx = self.retangulo.centerx - self.mapa.camera.camera_x
        cy = self.retangulo.centery - self.mapa.camera.camera_y
        if self.nome == 'taco':
            numero = (pygame.time.get_ticks() // 170) % len(self._taco_frames)
            imagem = self._taco_frames[numero]
            self.tela.blit(imagem, imagem.get_rect(center=(cx, cy)))
        elif self.nome == "marreta":
            if Item._marreta_imagem is not None:
                imagem = Item._marreta_imagem

                rect = imagem.get_rect(
                    center=(int(cx), int(cy))
                )

                self.tela.blit(imagem, rect)

        elif self.nome == 'medicamento':
            self.tela.blit(self._kit_imagem, self._kit_imagem.get_rect(center=(cx, cy)))
        else:
            pos = self.retangulo.move(-self.mapa.camera.camera_x,
                                      -self.mapa.camera.camera_y)

            pygame.draw.rect(self.tela, (139,69,19), pos, border_radius=3)
