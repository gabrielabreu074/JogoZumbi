
import random
import pygame

from codigo.item import Item


class SpawnItens:
    def __init__(self, tela, mapa, max_itens=10, intervalo=15000, criar_iniciais=True):
        self.tela = tela
        self.mapa = mapa

        self.max_itens = max_itens
        self.intervalo = intervalo

        self.itens = []

        self.probabilidades = [
            ("taco", 45),
            ("medicamento", 35),
            ("marreta", 20)
        ]

        # Cria os primeiros itens ao iniciar o sistema.
        if criar_iniciais:
            for _ in range(self.max_itens):
                if not self._criar_item():
                    break

        self.ultimo_spawn = pygame.time.get_ticks()

    def _criar_item(self):
        largura = self.mapa.largura_exterior
        altura = self.mapa.altura_exterior

        for _ in range(40):
            x = random.randint(0, largura - 20)
            y = random.randint(0, altura - 20)

            retangulo = pygame.Rect(x, y, 20, 20)

            # Verifica se a posição não possui obstáculos.
            if not self.mapa.pode_andar(retangulo):
                continue

            # Evita que os itens apareçam muito próximos.
            sobreposto = any(
                not item.coletado
                and item.retangulo.inflate(60, 60).colliderect(retangulo)
                for item in self.itens
            )

            if sobreposto:
                continue

            nome = random.choices(
                [item[0] for item in self.probabilidades],
                weights=[item[1] for item in self.probabilidades],
                k=1
            )[0]

            novo_item = Item(
                self.tela,
                self.mapa,
                nome,
                x,
                y
            )

            self.itens.append(novo_item)
            return True

        return False

    def atualizar(self):
        # Remove da lista os itens que já foram coletados.
        self.itens[:] = [
            item for item in self.itens
            if not item.coletado
        ]

        agora = pygame.time.get_ticks()

        if len(self.itens) >= self.max_itens:
            return

        if agora - self.ultimo_spawn >= self.intervalo:
            self._criar_item()
            self.ultimo_spawn = agora
