import pygame


class Arma:
    def __init__(self, nome, caminho_imagem, x, y, capacidade=12, municao=6, reserva=36):
        self.nome = nome
        self.capacidade = capacidade
        self.municao = min(municao, capacidade)
        self.reserva = reserva
        # Temporizadores em milissegundos do relógio do Pygame.
        self.automatico = False
        self.intervalo_disparo_ms = 340
        self.tempo_recarga_ms = 1000
        self.ultimo_disparo = -1000000
        self.recarregando = False
        self.inicio_recarga = 0
        self.dano = 25
        self.velocidade_projetil = 12
        self.alcance = 750

        imagem = pygame.image.load(caminho_imagem).convert_alpha()
        if nome == "Submetralhadora":
            largura = 80
            altura = round(
                imagem.get_height() * largura / imagem.get_width()
            )

            tamanho_chao = (largura, altura)
            tamanho_icone = (44, round(altura * 44 / largura))

        else:
            tamanho_chao = (68, 34) if nome == "Fuzil" else (46, 32)
            tamanho_icone = (40, 22) if nome == "Fuzil" else (36, 25)
        tamanho_icone = (40, 22) if nome == 'Fuzil' else (36, 25)
        self.imagem_chao = pygame.transform.smoothscale(imagem, tamanho_chao)
        self.icone = pygame.transform.scale(imagem, tamanho_icone)
        self.retangulo = self.imagem_chao.get_rect(center=(x, y))

    def esta_perto(self, personagem):
        posicao_arma = pygame.Vector2(self.retangulo.center)
        posicao_personagem = pygame.Vector2(personagem.retangulo.center)
        return posicao_arma.distance_to(posicao_personagem) <= 75

    def desenhar_chao(self, tela, camera):
        x = self.retangulo.x - camera.camera_x
        y = self.retangulo.y - camera.camera_y
        tela.blit(self.imagem_chao, (x, y))

    def disparar(self, agora):
        """Consome um disparo virtual apenas após o tempo de espera."""
        if (self.recarregando or self.municao <= 0 or
                agora - self.ultimo_disparo < self.intervalo_disparo_ms):
            return False
        self.ultimo_disparo = agora
        self.municao -= 1
        return True

    def iniciar_recarga(self, agora):
        if self.recarregando or self.municao >= self.capacidade or self.reserva <= 0:
            return False
        self.recarregando = True
        self.inicio_recarga = agora
        return True

    def atualizar_recarga(self, agora):
        if not self.recarregando or agora - self.inicio_recarga < self.tempo_recarga_ms:
            return False
        self.recarregando = False
        return self.recarregar()

    def recarregar(self):
        faltando = self.capacidade - self.municao
        quantidade = min(faltando, self.reserva)

        if quantidade <= 0:
            return False

        self.municao += quantidade
        self.reserva -= quantidade
        return True
