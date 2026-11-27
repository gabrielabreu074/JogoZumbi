
class Camera:
    def __init__(self):
        self.camera_x = 0
        self.camera_y = 0
        self.personagem = None

    def seguir(self, personagem):
        self.personagem = personagem

    @staticmethod
    def _posicao_eixo(posicao_personagem, tamanho_mapa, tamanho_tela):
        # Quando a casa é menor que a janela, centraliza e mostra margens vazias,
        # em vez de tentar exibir parte do mapa externo.
        if tamanho_mapa <= tamanho_tela:
            return (tamanho_mapa - tamanho_tela) / 2
        # Nos mapas maiores, acompanha o personagem sem ultrapassar as bordas.
        return max(0, min(tamanho_mapa - tamanho_tela,
                          posicao_personagem - tamanho_tela / 2))

    def atualizar(self):
        if self.personagem is None:
            return

        mapa = self.personagem.mapa
        largura_tela, altura_tela = mapa.tela.get_size()

        self.camera_x = self._posicao_eixo(
            self.personagem.retangulo.centerx, mapa.largura, largura_tela
        )
        self.camera_y = self._posicao_eixo(
            self.personagem.retangulo.centery, mapa.altura, altura_tela
        )
