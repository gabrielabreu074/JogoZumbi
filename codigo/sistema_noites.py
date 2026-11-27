"""Ciclo de 7 noites para Zoio e os Zumbis.

Nao depende de tempo real: atualizar(dt) e chamado apenas enquanto o jogo roda.
Ao salvar, basta incluir dados_para_save() no registro do SQLite.
"""


class SistemaNoites:
    TOTAL_NOITES = 7
    DURACAO_DIA = 45.0       # segundos no dia (mude aqui)
    DURACAO_NOITE = 90.0     # segundos por noite (mude aqui)

    def __init__(self):
        self.fase = 'dia'
        self.noite = 0  # zero significa: ainda nao chegou a primeira noite
        self.tempo_fase = 0.0
        self.vitoria = False
        self.aviso = 'DIA 1 - PREPARE-SE!'
        self.tempo_aviso = 3.5
        self._fontes = None
        self._sombra = None

    @property
    def numero_dificuldade(self):
        return max(1, min(self.TOTAL_NOITES, self.noite))

    def vida_zumbi(self):
        return 100 + (self.numero_dificuldade - 1) * 25

    def dano_zumbi(self):
        return 10 + (self.numero_dificuldade - 1) * 3

    def limite_zumbis(self):
        # A primeira noite chega a 20 zumbis simultaneos.
        # Cada noite seguinte soma mais 3 ao limite.
        if self.fase == 'noite':
            return 20 + (self.numero_dificuldade - 1) * 3

        # Durante o dia, preserva a dificuldade reduzida da versao anterior.
        limite_dia = 5 + (self.numero_dificuldade - 1) * 3
        return max(3, limite_dia // 2)

    def intervalo_spawn(self):
        if self.fase == 'dia':
            return 4500
        return max(900, 3000 - (self.numero_dificuldade - 1) * 350)

    def aplicar_status(self, zumbi, manter_proporcao=False):
        """Define HP e dano conforme a noite; nao altera hitbox nem movimento."""
        if not zumbi.vivo:
            return
        # Cada tipo recebe o mesmo bonus da noite, preservando sua base.
        bonus_vida = (self.numero_dificuldade - 1) * 25
        vida_nova = getattr(zumbi, 'vida_base', 100) + bonus_vida
        if manter_proporcao:
            vida_antiga_max = max(1, getattr(zumbi, 'vida_maxima', 100))
            percentual = max(0.0, min(1.0, zumbi.vida / vida_antiga_max))
            zumbi.vida = max(1, round(vida_nova * percentual))
        else:
            zumbi.vida = vida_nova
        zumbi.vida_maxima = vida_nova
        bonus_dano = (self.numero_dificuldade - 1) * 3
        zumbi.dano = getattr(zumbi, 'dano_base', 10) + bonus_dano

    @property
    def duracao_fase(self):
        return self.DURACAO_NOITE if self.fase == 'noite' else self.DURACAO_DIA

    @property
    def restante(self):
        return max(0.0, self.duracao_fase - self.tempo_fase)

    def atualizar(self, dt):
        """Retorna 'noite', 'dia', 'vitoria' ou None ao mudar de fase."""
        if self.vitoria:
            return None
        dt = max(0.0, float(dt))
        self.tempo_fase += dt
        self.tempo_aviso = max(0.0, self.tempo_aviso - dt)
        if self.tempo_fase < self.duracao_fase:
            return None
        self.tempo_fase = max(0.0, self.tempo_fase - self.duracao_fase)
        if self.fase == 'dia':
            self.fase = 'noite'
            self.noite += 1
            self.aviso = f'NOITE {self.noite} - ELES ESTAO CHEGANDO!'
            evento = 'noite'
        elif self.noite >= self.TOTAL_NOITES:
            self.vitoria = True
            self.tempo_fase = 0.0
            self.aviso = 'VOCE SOBREVIVEU AS 7 NOITES!'
            evento = 'vitoria'
        else:
            self.fase = 'dia'
            self.aviso = f'DIA {self.noite + 1} - PROCURE SUPRIMENTOS!'
            evento = 'dia'
        self.tempo_aviso = 4.0
        return evento

    def dados_para_save(self):
        return {
            'fase': self.fase,
            'noite': self.noite,
            'tempo_fase': round(self.tempo_fase, 3),
            'vitoria': self.vitoria,
        }

    def restaurar_save(self, dados):
        """Aceita saves antigos sem campo 'noites': comeca no DIA 1."""
        dados = dados if isinstance(dados, dict) else {}
        self.fase = dados.get('fase', 'dia')
        if self.fase not in ('dia', 'noite'):
            self.fase = 'dia'
        self.noite = max(0, min(self.TOTAL_NOITES, int(dados.get('noite', 0))))
        if self.fase == 'noite' and self.noite == 0:
            self.noite = 1
        self.tempo_fase = max(0.0, min(
            float(dados.get('tempo_fase', 0)), self.duracao_fase - 0.001
        ))
        self.vitoria = bool(dados.get('vitoria', False))
        self.aviso = ''
        self.tempo_aviso = 0.0
        self._sombra = None

    def desenhar(self, tela):
        """Escurece apenas o mundo, e desenha relogio/aviso antes do HUD."""
        import pygame

        if self._fontes is None:
            self._fontes = (
                pygame.font.Font(None, 32),
                pygame.font.Font(None, 62),
                pygame.font.Font(None, 42),
            )
        fonte, fonte_grande, fonte_media = self._fontes
        largura, altura = tela.get_size()
        if self.fase == 'noite' and not self.vitoria:
            if self._sombra is None or self._sombra.get_size() != (largura, altura):
                self._sombra = pygame.Surface((largura, altura), pygame.SRCALPHA)
                self._sombra.fill((9, 14, 35, 100))
            tela.blit(self._sombra, (0, 0))

        rotulo = f'NOITE {self.noite}' if self.fase == 'noite' else f'DIA {self.noite + 1}'
        segundos = int(self.restante + 0.999)
        minutos, segundos = divmod(segundos, 60)
        nome = f'{rotulo}  |  {minutos:02d}:{segundos:02d}'
        painel = pygame.Rect(largura - 350, 16, 328, 66)
        pygame.draw.rect(tela, (17, 23, 33), painel, border_radius=12)
        pygame.draw.rect(tela, (168, 177, 196), painel, width=1, border_radius=12)
        cor = (253, 173, 133) if self.fase == 'noite' else (253, 222, 150)
        texto = fonte.render(nome, True, cor)
        tela.blit(texto, texto.get_rect(center=(painel.centerx, painel.y + 23)))
        dificuldade = fonte.render(
            f'Zumbis: {self.limite_zumbis()}  |  HP: {self.vida_zumbi()}  |  Dano: {self.dano_zumbi()}',
            True, (221, 225, 230)
        )
        dificuldade = pygame.transform.smoothscale(dificuldade, (
            min(dificuldade.get_width(), 304), 22
        ))
        tela.blit(dificuldade, dificuldade.get_rect(center=(painel.centerx, painel.y + 48)))

        if self.tempo_aviso > 0 and self.aviso:
            texto = fonte_media.render(self.aviso, True, (246, 235, 202))
            fundo = texto.get_rect(center=(largura // 2, 135)).inflate(30, 20)
            pygame.draw.rect(tela, (15, 19, 29), fundo, border_radius=12)
            tela.blit(texto, texto.get_rect(center=fundo.center))

        if self.vitoria:
            camada = pygame.Surface((largura, altura), pygame.SRCALPHA)
            camada.fill((0, 0, 0, 195))
            tela.blit(camada, (0, 0))
            titulo = fonte_grande.render('VOCE SOBREVIVEU AS 7 NOITES!', True, (244, 228, 156))
            dica = fonte.render('ESC: menu de pausa  |  Novo Jogo: recomeçar', True, (237, 237, 237))
            tela.blit(titulo, titulo.get_rect(center=(largura // 2, altura // 2 - 36)))
            tela.blit(dica, dica.get_rect(center=(largura // 2, altura // 2 + 30)))
