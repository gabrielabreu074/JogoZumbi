
from pathlib import Path

import pygame


class HUD:

    def __init__(self, largura, altura):
        self.largura = largura
        self.altura = altura

        self.total_slots = 9
        self.tamanho_slot = 52
        self.espaco_slot = 5
        self.slot_selecionado = 0

        self.largura_hud = (
            self.total_slots * self.tamanho_slot
            + (self.total_slots - 1) * self.espaco_slot
        )

        self.x_hud = (largura - self.largura_hud) // 2
        self.y_hud = altura - 75

        self.fonte = pygame.font.SysFont("comicsans", 20)
        self.fonte_vida = pygame.font.SysFont("comicsans", 20)
        self.fonte_nome_arma = pygame.font.SysFont("Arial", 20, bold=True)
        self.fonte_municao = pygame.font.SysFont("Arial", 18)
        self.fonte_slot = pygame.font.Font(None, 18)

        pasta_itens = (
                Path(__file__).resolve().parent.parent
                / "imagens" / "itens"
        )

        self.icones_itens = {
            "taco": pygame.image.load(
                str(pasta_itens / "taco_hud.png")
            ).convert_alpha(),

            "medicamento": pygame.transform.smoothscale(
                pygame.image.load(
                    str(pasta_itens / "kit_medico.png")
                ).convert_alpha(),
                (38, 38)
            ),

            "marreta": pygame.transform.smoothscale(
                pygame.image.load(
                    str(pasta_itens / "marreta.png")
                ).convert_alpha(),
                (38, 38)
            )
        }

    def atualizar(self, eventos):
        for evento in eventos:
            if evento.type == pygame.KEYDOWN and pygame.K_1 <= evento.key <= pygame.K_9:
               self.slot_selecionado = evento.key - pygame.K_1

    def desenhar(
        self,
        tela,
        vida,
        vida_maxima,
        itens,
        arma=None,
        kits_medicos=0,
        municoes=None,
        armas_disponiveis=None
    ):
        armas_disponiveis = armas_disponiveis or {}

        for i in range(self.total_slots):
            x = self.x_hud + i * (
                self.tamanho_slot + self.espaco_slot
            )

            retangulo = pygame.Rect(
                x,
                self.y_hud,
                self.tamanho_slot,
                self.tamanho_slot
            )

            pygame.draw.rect(
                tela,
                (25, 25, 25),
                retangulo,
                border_radius=5
            )

            if i == self.slot_selecionado:
                cor = (255, 220, 80)
                espessura = 4
            else:
                cor = (130, 130, 130)
                espessura = 2

            pygame.draw.rect(
                tela,
                cor,
                retangulo,
                espessura,
                border_radius=5
            )

            numero = self.fonte.render(
                str(i + 1),
                True,
                (220, 220, 220)
            )

            tela.blit(numero, (x + 4, self.y_hud + 2))

            if i < len(itens):
                slot = itens[i]

                if slot.item is not None:
                    dono = armas_disponiveis.get(slot.item)

                    if dono is not None:
                        icone = dono.icone
                    else:
                        icone = self.icones_itens.get(slot.item)

                    if icone is not None:
                        icone_rect = icone.get_rect(
                            center=(x + 26, self.y_hud + 27)
                        )
                        tela.blit(icone, icone_rect)

                    else:
                        nome_curto = (
                            slot.item if len(slot.item) <= 6
                            else slot.item[:5] + "."
                        )

                        texto_item = self.fonte_slot.render(
                            nome_curto,
                            True,
                            (255, 255, 255)
                        )

                        tela.blit(
                            texto_item,
                            (x + 5, self.y_hud + 20)
                        )

                    if slot.quantidade > 1:
                        quantidade = self.fonte_slot.render(
                            str(slot.quantidade),
                            True,
                            (255, 255, 255)
                        )

                        tela.blit(
                            quantidade,
                            (x + 37, self.y_hud + 38)
                        )

        # Barra de vida
        x_vida = self.x_hud
        y_vida = self.y_hud - 28

        texto_vida = self.fonte_vida.render(
            "VIDA",
            True,
            (255, 255, 255)
        )

        tela.blit(texto_vida, (x_vida, y_vida))

        if vida_maxima > 0:
            proporcao = max(0, min(vida / vida_maxima, 1))
        else:
            proporcao = 0

        largura_barra = 180
        altura_barra = 16

        barra_fundo = pygame.Rect(
            x_vida + 75,
            y_vida + 5,
            largura_barra,
            altura_barra
        )

        pygame.draw.rect(
            tela,
            (70, 30, 30),
            barra_fundo,
            border_radius=4
        )

        largura_preenchida = int(largura_barra * proporcao)

        if largura_preenchida > 0:
            barra_vida = pygame.Rect(
                barra_fundo.x,
                barra_fundo.y,
                largura_preenchida,
                altura_barra
            )

            pygame.draw.rect(
                tela,
                (220, 35, 35),
                barra_vida,
                border_radius=4
            )

        texto_valor = self.fonte_vida.render(
            f"{max(0, vida)}/{vida_maxima}",
            True,
            (255, 255, 255)
        )

        tela.blit(
            texto_valor,
            (barra_fundo.right + 10, y_vida)
        )

        # Kits médicos continuam fora dos slots.
        aviso_kit = self.fonte_municao.render(
            f"Kits médicos: {kits_medicos}  [H para usar]",
            True,
            (212, 236, 210)
        )

        tela.blit(aviso_kit, (x_vida, y_vida - 24))

        # Painel da arma selecionada.
        if (
            arma is not None
            and self.slot_selecionado < len(itens)
            and itens[self.slot_selecionado].item == arma.nome
        ):
            self.desenhar_painel_arma(tela, arma)

    def desenhar_painel_arma(self, tela, arma):
        largura = 224
        altura = 88

        x = self.largura - largura - 20
        y = self.altura - altura - 20

        painel = pygame.Surface(
            (largura, altura),
            pygame.SRCALPHA
        )

        painel.fill((18, 20, 26, 165))

        pygame.draw.rect(
            painel,
            (220, 220, 220, 110),
            painel.get_rect(),
            width=1,
            border_radius=8
        )

        nome = self.fonte_nome_arma.render(
            arma.nome,
            True,
            (255, 255, 255)
        )

        painel.blit(nome, (12, 8))

        status = (
            "RECARREGANDO..."
            if arma.recarregando
            else f"Munição: {arma.municao} / {arma.capacidade}"
        )

        municao = self.fonte_municao.render(
            status,
            True,
            (235, 235, 235)
        )

        painel.blit(municao, (12, 37))

        reserva = self.fonte_municao.render(
            f"Reserva: {arma.reserva}",
            True,
            (195, 195, 195)
        )

        painel.blit(reserva, (12, 61))

        tela.blit(painel, (x, y))
