import pygame
from codigo.slot import Slot

class Inventario:
    def __init__(self):
        self.slots = []
        for i in range(24):
            slot = Slot(0)
            self.slots.append(slot)
        self.slot_arrastado = None

    def adicionar(self, item, quantidade, limite_pilha):
        for i in range(24):
            if self.slots[i].item is not None and self.slots[i].item == item:
               quantidade = self.slots[i].adicionar_item(item,quantidade)
            if quantidade == 0:
                    break
        for i in range(24):
            if quantidade == 0:
                break
            if self.slots[i].item is None:
                self.slots[i].limite_pilha = limite_pilha
                quantidade = self.slots[i].adicionar_item(item, quantidade)
        return quantidade

    def remover(self, item, quantidade):
        restante = quantidade
        for slot in self.slots:
            if slot.item == item:
                remover = min(slot.quantidade, restante)
                slot.quantidade -= remover
                restante -= remover
                if slot.quantidade == 0:
                    slot.item = None
                    slot.limite_pilha = 0
                if restante == 0:
                    break
        return quantidade - restante

    def desenhar(self, tela, arma):
        fonte = pygame.font.Font(None, 35)

        # Painel externo
        pygame.draw.rect(tela, "gray", (40, 70, 560, 340))

        # Painel interno
        pygame.draw.rect(tela, "black", (45, 75, 550, 330))

        titulo = fonte.render("HOT - BAR", True, "White",)
        titulo_mochila = fonte.render("MOCHILA", True, "White",)
        for i, slot in enumerate(self.slots):
            if i < 9:
                x = 80 + i * 54
                y = 130
                cor = (180, 180, 180)
            else:
                coluna = (i - 9) % 8
                linha =  (i - 9) // 8
                x = 80 + coluna * 56
                y = 220 + linha * 56
                cor = (90, 90, 90)

            pygame.draw.rect(tela, cor, (x, y, 48, 48))
            numero = fonte.render(str(i + 1), True, "black")
            tela.blit(numero, (x + 5, y + 5))
            if slot.item is not None and i != self.slot_arrastado:
                if arma is not None and slot.item == arma.nome:
                    retangulo_arma = arma.icone.get_rect(center=(x + 24, y + 24))
                    tela.blit(arma.icone, retangulo_arma)
                else:
                    texto = fonte.render(f"{slot.item} x{slot.quantidade}", True, "black")
                    tela.blit(texto, (x + 5, y + 25))

        tela.blit(titulo, (100, 95))
        tela.blit(titulo_mochila, (100,190))

    def obter_slot_mouse(self,posicao_mouse):
        for i, slot in enumerate(self.slots):
            if i < 9:
                x = 80 + i * 54
                y = 130
            else:
                coluna = (i - 9) % 8
                linha = (i - 9) // 8
                x = 80 + coluna * 56
                y = 220 + linha * 56
            retangulo_slot = pygame.Rect(x, y, 48, 48)
            if retangulo_slot.collidepoint(posicao_mouse):
                return i
        return None


