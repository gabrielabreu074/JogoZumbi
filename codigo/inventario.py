
import pygame

from codigo.slot import Slot


class Inventario:
    def __init__(self):
        self.slots = [Slot(0) for _ in range(24)]
        self.slot_arrastado = None

    @property
    def itens(self):
        """Compatibilidade temporária com partes antigas do projeto."""
        return [slot.item for slot in self.slots if slot.item is not None]

    @itens.setter
    def itens(self, lista):
        """Permite carregar salvamentos antigos com listas de nomes."""
        self.slots = [Slot(0) for _ in range(24)]

        for item in lista:
            limite = 5 if item == "medicamento" else 1
            self.adicionar(item, 1, limite)

    def adicionar(self, item, quantidade=1, limite_pilha=1):
        restante = quantidade

        if quantidade <= 0 or limite_pilha <= 0:
            return restante

        # Primeiro tenta completar pilhas existentes.
        for slot in self.slots:
            if slot.item == item:
                restante = slot.adicionar_item(item, restante)

                if restante == 0:
                    return 0

        # Depois utiliza slots vazios.
        for slot in self.slots:
            if slot.item is None:
                slot.limite_pilha = limite_pilha
                restante = slot.adicionar_item(item, restante)

                if restante == 0:
                    return 0

        return restante

    def remover(self, item, quantidade=1):
        restante = quantidade

        for slot in self.slots:
            if slot.item == item:
                removido = min(slot.quantidade, restante)
                slot.quantidade -= removido
                restante -= removido

                if slot.quantidade == 0:
                    slot.item = None
                    slot.limite_pilha = 0

                if restante == 0:
                    break

        return quantidade - restante

    def trocar_slots(self, origem, destino):
        if origem == destino:
            return

        if not (0 <= origem < len(self.slots)):
            return

        if not (0 <= destino < len(self.slots)):
            return

        slot_origem = self.slots[origem]
        slot_destino = self.slots[destino]

        # Se forem itens iguais, tenta empilhar.
        if (
            slot_origem.item is not None
            and slot_origem.item == slot_destino.item
        ):
            restante = slot_destino.adicionar_item(
                slot_origem.item,
                slot_origem.quantidade
            )

            slot_origem.quantidade = restante

            if restante == 0:
                slot_origem.item = None
                slot_origem.limite_pilha = 0

            return

        # Caso contrário, troca os conteúdos.
        (
            slot_origem.item,
            slot_destino.item
        ) = (
            slot_destino.item,
            slot_origem.item
        )

        (
            slot_origem.quantidade,
            slot_destino.quantidade
        ) = (
            slot_destino.quantidade,
            slot_origem.quantidade
        )

        (
            slot_origem.limite_pilha,
            slot_destino.limite_pilha
        ) = (
            slot_destino.limite_pilha,
            slot_origem.limite_pilha
        )

    def desenhar(self, tela, armas_disponiveis=None):
        fonte = pygame.font.Font(None, 35)
        fonte_item = pygame.font.Font(None, 21)

        pygame.draw.rect(tela, "gray", (40, 70, 560, 340))
        pygame.draw.rect(tela, "black", (45, 75, 550, 330))

        tela.blit(fonte.render("HOTBAR", True, "white"), (80, 95))
        tela.blit(fonte.render("MOCHILA", True, "white"), (80, 190))

        armas_disponiveis = armas_disponiveis or {}

        for i, slot in enumerate(self.slots):
            if i < 9:
                coluna = i
                linha = 0
                x = 80 + coluna * 54
                y = 130
                cor = (180, 180, 180)
            else:
                coluna = (i - 9) % 8
                linha = (i - 9) // 8
                x = 80 + coluna * 56
                y = 220 + linha * 56
                cor = (90, 90, 90)

            pygame.draw.rect(tela, cor, (x, y, 48, 48))

            if slot.item is not None and i != self.slot_arrastado:
                arma = armas_disponiveis.get(slot.item)

                if arma is not None:
                    icone = arma.icone
                    retangulo = icone.get_rect(
                        center=(x + 24, y + 24)
                    )
                    tela.blit(icone, retangulo)
                else:
                    nome = slot.item
                    texto = fonte_item.render(
                        nome[:8],
                        True,
                        "black"
                    )
                    tela.blit(texto, (x + 3, y + 5))

                    quantidade = fonte_item.render(
                        f"x{slot.quantidade}",
                        True,
                        "black"
                    )
                    tela.blit(quantidade, (x + 3, y + 27))

            numero = fonte_item.render(str(i + 1), True, "black")
            tela.blit(numero, (x + 2, y + 2))

    def obter_slot_mouse(self, posicao_mouse):
        for i in range(len(self.slots)):
            if i < 9:
                x = 80 + i * 54
                y = 130
            else:
                coluna = (i - 9) % 8
                linha = (i - 9) // 8
                x = 80 + coluna * 56
                y = 220 + linha * 56

            retangulo = pygame.Rect(x, y, 48, 48)

            if retangulo.collidepoint(posicao_mouse):
                return i

        return None
