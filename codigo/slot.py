class Slot:
    def __init__ (self, limite_pilha):
        self.item = None
        self.quantidade = 0
        self.limite_pilha = limite_pilha

    def espaco_restante(self):
        return self.limite_pilha - self.quantidade

    def adicionar_item(self, item, quantidade):
        if self.item is None:
            self.item = item

        if self.item == item:
            espaco = self.espaco_restante()
            adicionado = min(espaco, quantidade)
            self.quantidade += adicionado
            return quantidade - adicionado

        return quantidade