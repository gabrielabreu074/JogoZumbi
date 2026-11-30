"""Menu ESC, volume geral e preferencias persistentes do Zoio e os Zumbis."""
import json
from pathlib import Path

import pygame


class PreferenciasAudio:
    """Guarda o volume independentemente dos tres slots de partidas."""
    def __init__(self, pasta_jogo):
        pasta = Path(pasta_jogo) / "saves"
        pasta.mkdir(exist_ok=True)
        self.arquivo = pasta / "configuracoes.json"
        self.volume = 1.0
        if self.arquivo.is_file():
            try:
                dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
                self.volume = self._limitar(float(dados.get("volume", 1.0)))
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                self.volume = 1.0

    @staticmethod
    def _limitar(valor):
        return max(0.0, min(1.0, valor))

    def ajustar(self, valor):
        self.volume = self._limitar(float(valor))

    def salvar(self):
        self.arquivo.write_text(
            json.dumps({"volume": round(self.volume, 2)}, indent=2),
            encoding="utf-8",
        )


class MenuPausa:
    """Desenha as telas de pausa e volume, sem alterar o jogo por conta propria."""
    def __init__(self, largura, altura, arquivo_fonte):
        self.largura = largura
        self.altura = altura
        self.fonte_titulo = pygame.font.Font(str(arquivo_fonte), 67)
        self.fonte_botao = pygame.font.Font(str(arquivo_fonte), 38)
        self.fonte_normal = pygame.font.Font(None, 32)
        self.fonte_pequena = pygame.font.Font(None, 25)

        self.painel_pausa = pygame.Rect(370, 77, 540, 568)
        self.botoes = {
            "continuar": pygame.Rect(443, 239, 394, 60),
            "salvar": pygame.Rect(443, 309, 394, 60),
            "volume": pygame.Rect(443, 379, 394, 60),
            "menu": pygame.Rect(443, 449, 394, 60),
            "sair": pygame.Rect(443, 519, 394, 60),
        }
        self.painel_volume = pygame.Rect(360, 154, 560, 420)
        self.barra_volume = pygame.Rect(442, 359, 396, 12)
        self.botao_voltar = pygame.Rect(512, 462, 256, 58)
        self.arrastando = False

    def acao_pausa(self, posicao):
        for nome, retangulo in self.botoes.items():
            if retangulo.collidepoint(posicao):
                return nome
        return None

    def volume_pelo_mouse(self, posicao):
        return max(0.0, min(1.0, (posicao[0] - self.barra_volume.x) / self.barra_volume.w))

    def clicar_volume(self, posicao):
        if self.barra_volume.inflate(32, 46).collidepoint(posicao):
            self.arrastando = True
            return self.volume_pelo_mouse(posicao)
        return None

    def _fundo(self, tela, imagem_congelada):
        # Sempre redesenha o ultimo quadro original: evita escurecer a tela
        # repetidas vezes e impede o jogo/zumbis de se atualizarem.
        if imagem_congelada is not None:
            tela.blit(imagem_congelada, (0, 0))
        else:
            tela.fill((18, 21, 27))
        sombra = pygame.Surface((self.largura, self.altura), pygame.SRCALPHA)
        sombra.fill((3, 7, 13, 194))
        tela.blit(sombra, (0, 0))

    @staticmethod
    def _painel(tela, area):
        sombra = area.move(0, 9)
        pygame.draw.rect(tela, (2, 4, 10), sombra, border_radius=25)
        pygame.draw.rect(tela, (22, 26, 35), area, border_radius=25)
        pygame.draw.rect(tela, (93, 105, 121), area, 2, border_radius=25)
        pygame.draw.line(tela, (192, 45, 51), (area.x+30, area.y+15),
                         (area.right-30, area.y+15), 4)

    def desenhar_pausa(self, tela, imagem_congelada, posicao_mouse, pode_salvar):
        self._fundo(tela, imagem_congelada)
        self._painel(tela, self.painel_pausa)
        titulo = self.fonte_titulo.render("JOGO PAUSADO", True, (246, 246, 247))
        tela.blit(titulo, titulo.get_rect(center=(self.largura//2, 158)))
        subtitulo = self.fonte_pequena.render("ESC para continuar a partida", True,
                                            (164, 172, 187))
        tela.blit(subtitulo, subtitulo.get_rect(center=(self.largura//2, 204)))

        rotulos = {
            "continuar": "CONTINUAR",
            "salvar": "SALVAR PARTIDA",
            "volume": "VOLUME",
            "menu": "MENU INICIAL",
            "sair": "SAIR DO JOGO",
        }
        for nome, area in self.botoes.items():
            habilitado = nome != "salvar" or pode_salvar
            sobre = area.collidepoint(posicao_mouse) and habilitado
            if not habilitado:
                cor = (55, 57, 62)
            elif nome == "sair":
                cor = (154, 46, 48) if sobre else (111, 36, 42)
            else:
                cor = (60, 91, 126) if sobre else (39, 47, 60)
            pygame.draw.rect(tela, cor, area, border_radius=12)
            pygame.draw.rect(tela, (119, 135, 151) if sobre else (72, 80, 94),
                             area, 2, border_radius=12)
            texto = self.fonte_botao.render(rotulos[nome], True,
                           (238, 240, 245) if habilitado else (145, 146, 154))
            tela.blit(texto, texto.get_rect(center=area.center))
        dica = self.fonte_pequena.render(
            "Salve a partida antes de sair para nao perder seu progresso.",
            True, (174, 180, 191))
        tela.blit(dica, dica.get_rect(center=(self.largura//2, 616)))

    def desenhar_volume(self, tela, imagem_congelada, volume, posicao_mouse):
        self._fundo(tela, imagem_congelada)
        self._painel(tela, self.painel_volume)
        titulo = self.fonte_titulo.render("VOLUME", True, (247, 247, 249))
        tela.blit(titulo, titulo.get_rect(center=(self.largura//2, 229)))
        texto = self.fonte_normal.render(f"VOLUME GERAL: {round(volume * 100)}%",
                                         True, (226, 231, 240))
        tela.blit(texto, texto.get_rect(center=(self.largura//2, 310)))

        pygame.draw.rect(tela, (80, 90, 105), self.barra_volume, border_radius=6)
        preenchimento = self.barra_volume.copy()
        preenchimento.width = max(0, round(self.barra_volume.width * volume))
        if preenchimento.width:
            pygame.draw.rect(tela, (203, 64, 70), preenchimento, border_radius=6)
        x = round(self.barra_volume.x + volume * self.barra_volume.w)
        pygame.draw.circle(tela, (248, 248, 249), (x, self.barra_volume.centery), 13)
        pygame.draw.circle(tela, (180, 189, 205), (x, self.barra_volume.centery), 13, 2)
        dica = self.fonte_pequena.render(
            "Arraste a barra ou use as setas esquerda/direita.",
            True, (178, 186, 199))
        tela.blit(dica, dica.get_rect(center=(self.largura//2, 412)))
        sobre = self.botao_voltar.collidepoint(posicao_mouse)
        pygame.draw.rect(tela, (63, 91, 123) if sobre else (42, 51, 66),
                         self.botao_voltar, border_radius=12)
        pygame.draw.rect(tela, (111, 125, 142), self.botao_voltar, 2, border_radius=12)
        voltar = self.fonte_botao.render("VOLTAR", True, (245, 245, 247))
        tela.blit(voltar, voltar.get_rect(center=self.botao_voltar.center))
