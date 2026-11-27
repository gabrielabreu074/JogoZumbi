"""Adaptador do mapa de chunks de 256px ao jogo (72px por tile na tela).

Todas as entidades do jogo usam coordenadas de 72px/tile (jogo), e o
loader converte para coordenadas da arte 256px/tile apenas para objetos TMX.
"""
import math
from pathlib import Path

import pygame

from cidade_mapa.config import TILE, MUNDO_LARGURA, MUNDO_ALTURA, T
from cidade_mapa.chunks import ChunkManager, InteriorArea
from cidade_mapa.tiles import TileAtlas
from codigo.sistema_saque import OBJETOS_SAQUE, sortear_saque
from codigo.catalogo_armas import ARMAS


class Mapa:
    tamanho_tile = 72
    escala_tmx = tamanho_tile / TILE

    def __init__(self, tela, camera):
        self.tela = tela
        self.camera = camera
        self.mundo = ChunkManager(max_cache=32)
        self.atlas = TileAtlas()
        self.interior = None
        self.nome_interior = None
        self.local_id = None
        self.flags = {}
        self.inventario_cenario = []
        self.posicao_exterior = None
        self.ultimo_loot = None
        self._atualizar_dimensoes()
        # Início na primeira cidade, perto de uma casa e do hospital.
        self.posicao_inicial = self.procurar_posicao_livre(34, 36)
        self.mensagem = ''
        self.mensagem_ate = 0
        self.mostrar_colisoes = False
        self.overlay_colisao = pygame.Surface((72, 72), pygame.SRCALPHA)
        self.overlay_colisao.fill((220, 20, 20, 85))

    @property
    def dentro(self):
        return self.interior is not None

    @property
    def area(self):
        return self.interior if self.interior else self.mundo

    @property
    def largura_exterior(self):
        return MUNDO_LARGURA * self.tamanho_tile

    @property
    def altura_exterior(self):
        return MUNDO_ALTURA * self.tamanho_tile

    def _atualizar_dimensoes(self):
        if self.interior:
            self.colunas, self.linhas = self.interior.width, self.interior.height
        else:
            self.colunas, self.linhas = MUNDO_LARGURA, MUNDO_ALTURA
        self.largura = self.colunas * self.tamanho_tile
        self.altura = self.linhas * self.tamanho_tile

    def reiniciar(self):
        self.interior = None
        self.nome_interior = None
        self.local_id = None
        self.flags.clear()
        self.inventario_cenario.clear()
        self.posicao_exterior = None
        self.ultimo_loot = None
        self._atualizar_dimensoes()
        self.mensagem = ''

    def dados_para_save(self):
        """Captura informações do cenário que não são coordenadas do player."""
        return {
            "dentro": self.dentro,
            "nome_interior": self.nome_interior,
            "local_id": self.local_id,
            "posicao_exterior": list(self.posicao_exterior) if self.posicao_exterior else None,
            "flags": dict(self.flags),
            "inventario_cenario": list(self.inventario_cenario),
        }

    def restaurar_save(self, dados):
        """Restaura o interior, interações e a porta de retorno para a rua."""
        self.reiniciar()
        self.flags.update(dados.get("flags", {}))
        self.inventario_cenario.extend(dados.get("inventario_cenario", []))
        pos = dados.get("posicao_exterior")
        self.posicao_exterior = tuple(pos) if pos is not None else None
        if dados.get("dentro"):
            nome = dados.get("nome_interior")
            pasta = Path(__file__).resolve().parent.parent / "cidade_mapa" / "mapas" / "interiores"
            if (not isinstance(nome, str) or Path(nome).name != nome
                    or not nome.endswith(".tmx") or not (pasta / nome).is_file()):
                raise ValueError("O interior registrado no save não existe: " + str(nome))
            self.interior = InteriorArea(nome)
            self.nome_interior = nome
            self.local_id = dados.get("local_id")
        self._atualizar_dimensoes()

    def avisar(self, mensagem):
        self.mensagem = mensagem
        self.mensagem_ate = pygame.time.get_ticks() + 4000

    def livre(self, coluna, linha):
        return not self.area.is_solid(coluna, linha, self.flags)

    def pode_andar(self, retangulo):
        if (retangulo.left < 0 or retangulo.top < 0 or
                retangulo.right > self.largura or retangulo.bottom > self.altura):
            return False
        t = self.tamanho_tile
        for ty in range(retangulo.top // t, (retangulo.bottom - 1) // t + 1):
            for tx in range(retangulo.left // t, (retangulo.right - 1) // t + 1):
                if not self.livre(tx, ty):
                    return False
        return True

    def procurar_posicao_livre(self, tx, ty):
        """Procura o centro de uma célula transitável perto da indicada."""
        t = self.tamanho_tile
        for raio in range(0, 22):
            for y in range(ty - raio, ty + raio + 1):
                for x in range(tx - raio, tx + raio + 1):
                    if abs(x-tx) != raio and abs(y-ty) != raio:
                        continue
                    centro = (x*t+t//2, y*t+t//2)
                    if self.pode_andar(pygame.Rect(centro[0]-15, centro[1]-15, 30, 30)):
                        return centro
        raise RuntimeError('Não foi possível encontrar chão livre perto da posição inicial.')

    def encontrar_objeto_livre(self, centro, distancia_min=80, max_raio=5):
        t = self.tamanho_tile
        cx,cy=centro
        tx,ty=int(cx//t),int(cy//t)
        for raio in range(1,max_raio+1):
            for dy in range(-raio,raio+1):
                for dx in range(-raio,raio+1):
                    if max(abs(dx),abs(dy))!=raio: continue
                    x=(tx+dx)*t+t//2
                    y=(ty+dy)*t+t//2
                    if math.hypot(x-cx,y-cy)<distancia_min: continue
                    if self.pode_andar(pygame.Rect(x-24,y-18,48,36)):
                        return x,y
        return cx,cy

    def _chave_saque(self, x, y):
        """A mesma textura usada em várias casas não compartilha o mesmo saque."""
        casa = self.local_id or 'local_sem_id'
        return f'saque:{casa}:{self.nome_interior}:{x}:{y}'

    def _objeto_saqueavel(self, x, y):
        if not self.dentro or not (0 <= x < self.colunas and 0 <= y < self.linhas):
            return None
        _, _, objeto = self.area.ids(x, y)
        for nome in OBJETOS_SAQUE:
            if objeto == T[nome]:
                return nome
        return None

    def _alvo_saque_proximo(self, personagem):
        """Detecta caixas/móveis existentes nos tiles, sem exigir objetos TMX."""
        if not self.dentro:
            return None
        px, py = personagem.retangulo.center
        t = self.tamanho_tile
        tx, ty = px // t, py // t
        candidatos = []
        for y in range(max(0, ty-2), min(self.linhas, ty+3)):
            for x in range(max(0, tx-2), min(self.colunas, tx+3)):
                # Só vasculha o móvel do próprio quadrado ou de um vizinho
                # direto; impede coletar através de paredes/diagonais.
                if abs(x-tx) + abs(y-ty) > 1:
                    continue
                nome = self._objeto_saqueavel(x, y)
                if nome is None or self.area.action_at(x, y):
                    continue  # as interações próprias do TMX têm prioridade
                d = math.hypot(x*t+t/2-px, y*t+t/2-py)
                if d <= t*1.45:
                    obj = {'props': {'acao': 'saquear',
                                     'id': f'{x}_{y}',
                                     'tile_x': x, 'tile_y': y,
                                     'tipo_objeto': nome,
                                     'descricao': 'Vasculhar ' + OBJETOS_SAQUE[nome]}}
                    candidatos.append((d, obj, 'Saque'))
        return min(candidatos, key=lambda c: c[0]) if candidatos else None

    def _recolher_saque(self, personagem, chave, objeto):
        if self.flags.get(chave):
            self.avisar('Este objeto já foi vasculhado.')
            return
        armas = getattr(personagem, 'armas_disponiveis', {})
        # O HUD tem 9 espaços: quando cheio, evita sortear uma arma nova.
        if len(personagem.inventario.itens) >= 9:
            armas = set(armas).union(ARMAS)
        self.ultimo_loot = sortear_saque(objeto, self.nome_interior or '', armas)
        self.flags[chave] = True
        # A aplicação no inventário é feita pelo main.py imediatamente após E.

    def desenhar(self):
        # Limpa a tela INTEIRA a cada quadro. Os interiores possuem apenas
        # 1008 px de largura, enquanto a janela tem 1280 px; sem limpar,
        # as laterais preservavam imagens do mapa exterior/quadro anterior.
        self.tela.fill((15, 17, 22) if self.dentro else (18, 21, 23))

        t = self.tamanho_tile
        camera_x, camera_y = self.camera.camera_x, self.camera.camera_y
        sw,sh = self.tela.get_size()
        if not self.dentro:
            # O chunk manager espera pixels nativos do TMX, não pixels do jogo.
            self.mundo.prepare_visible(
                (camera_x/self.escala_tmx,camera_y/self.escala_tmx),
                (sw,sh),self.escala_tmx)
        x0=max(0,int(camera_x//t)-1)
        y0=max(0,int(camera_y//t)-1)
        x1=min(self.colunas,int((camera_x+sw)//t)+2)
        y1=min(self.linhas,int((camera_y+sh)//t)+2)
        for y in range(y0,y1):
            sy=round(y*t-camera_y)
            for x in range(x0,x1):
                sx=round(x*t-camera_x)
                terreno,estrutura,objeto=self.area.ids(x,y)
                acao=self.area.action_at(x,y)
                if acao:
                    chave=(self.local_id or 'exterior')+':'+str(acao.get('id',''))
                    if objeto==T['armario'] and self.flags.get(chave):
                        objeto=T['armario_aberto']
                    if objeto==T['chave'] and self.flags.get(chave):
                        objeto=None
                saqueado = bool(self.dentro and self._objeto_saqueavel(x, y)
                               and self.flags.get(self._chave_saque(x, y)))
                if saqueado and objeto == T['armario']:
                    objeto = T['armario_aberto']
                if self.dentro and objeto==T['porta_trancada'] and self.flags.get('arsenal_aberto'):
                    objeto=T['porta_aberta']
                for id_tile in (terreno, estrutura, objeto):
                    if id_tile is not None:
                        self.tela.blit(self.atlas.get(id_tile,self.escala_tmx),(sx,sy))
                if saqueado:
                    # Marca discreta indica que esta caixa/móvel já foi revistado.
                    pygame.draw.rect(self.tela, (43, 112, 72),
                                     (sx+t-17, sy+4, 13, 13), border_radius=3)
                    pygame.draw.line(self.tela, (225, 245, 224),
                                     (sx+t-14, sy+10), (sx+t-11, sy+13), 2)
                    pygame.draw.line(self.tela, (225, 245, 224),
                                     (sx+t-11, sy+13), (sx+t-7, sy+7), 2)
                if self.mostrar_colisoes and not self.livre(x,y):
                    self.tela.blit(self.overlay_colisao,(sx,sy))

    def alvo_interacao(self, personagem):
        px, py = personagem.retangulo.center
        t = self.tamanho_tile
        # O loader de TMX trabalha com px nativos, 256 por tile.
        itens = self.area.nearby(px/self.escala_tmx, py/self.escala_tmx,
                                 reach=TILE*1.55)
        candidatos = []
        for distancia_tmx, obj, x_tmx, y_tmx, grupo in itens:
            x, y = x_tmx*self.escala_tmx, y_tmx*self.escala_tmx
            if grupo == 'Portais':
                if not self.dentro and str(obj['props'].get('local','')).startswith('rural_'):
                    candidatos.append((distancia_tmx*self.escala_tmx, obj, grupo))
                    continue
                # Portas precisam estar à frente do personagem, nunca ao lado.
                dx, dy = abs(x-px), y-py
                if dx > t*.72:
                    continue
                if self.dentro:
                    if not (-t*.1 <= dy <= t*1.5):
                        continue
                elif not (-t*1.5 <= dy <= t*.1):
                    continue
            candidatos.append((distancia_tmx*self.escala_tmx, obj, grupo))

        saque = self._alvo_saque_proximo(personagem)
        if saque:
            candidatos.append(saque)
        if candidatos:
            _, obj, grupo = min(candidatos, key=lambda item: item[0])
            return obj, grupo
        return None

    def interagir(self, personagem):
        """Retorna True se mudou entre mundo exterior e interior."""
        self.ultimo_loot = None
        alvo=self.alvo_interacao(personagem)
        if alvo is None:
            self.avisar('Nenhuma porta ou objeto acessível por aqui.')
            return False
        obj,grupo=alvo
        props=obj['props']
        if grupo == 'Saque':
            chave = self._chave_saque(int(props['tile_x']), int(props['tile_y']))
            self._recolher_saque(personagem, chave, props['tipo_objeto'])
            return False
        if grupo=='Portais':
            destino=props.get('destino','exterior')
            if destino=='exterior':
                self.interior=None
                self.nome_interior=None
                self.local_id=None
                self._atualizar_dimensoes()
                personagem.retangulo.center=self.posicao_exterior or self.posicao_inicial
                self.avisar('Você saiu do prédio.')
                return True
            variante=props.get('variante','0')
            nome=f'casa_{int(variante)%6}.tmx' if destino=='casa' else destino+'.tmx'
            arquivo=Path(__file__).resolve().parent.parent/'cidade_mapa'/'mapas'/'interiores'/nome
            if not arquivo.is_file():
                self.avisar('Interior não encontrado: '+nome)
                return False
            self.posicao_exterior=personagem.retangulo.center
            self.interior=InteriorArea(nome)
            self.nome_interior=nome
            self.local_id=props.get('local','')
            self._atualizar_dimensoes()
            personagem.retangulo.center=self.procurar_posicao_livre(7,10)
            self.avisar('Entrou em '+destino.replace('_',' ')+'. E na saída para voltar.')
            return True

        acao=props.get('acao','')
        id_=props.get('id','objeto')
        chave=(self.local_id or 'exterior')+':'+id_
        if acao=='chave':
            if 'chave_arsenal' not in self.inventario_cenario:
                self.inventario_cenario.append('chave_arsenal')
            if 'chave_arsenal' not in personagem.inventario.itens:
                personagem.inventario.adicionar('chave_arsenal')
            self.flags[chave]=True
            self.avisar('Chave do arsenal encontrada.')
        elif acao=='arsenal':
            if 'chave_arsenal' in self.inventario_cenario:
                self.flags['arsenal_aberto']=True
                self.avisar('Arsenal destrancado.')
            else:
                self.avisar('Procure a chave na delegacia.')
        elif acao in ('armario', 'vasculhar'):
            self._recolher_saque(personagem, chave,
                                'armario' if acao == 'armario' else 'arquivo')
        elif acao=='gerador':
            self.flags[chave]=not self.flags.get(chave,False)
            self.avisar('Gerador '+('ligado.' if self.flags[chave] else 'desligado.'))
        elif acao=='andar' and self.dentro and self.nome_interior.startswith('hospital'):
            nome='hospital.tmx' if self.nome_interior=='hospital_2.tmx' else 'hospital_2.tmx'
            self.interior=InteriorArea(nome)
            self.nome_interior=nome
            self._atualizar_dimensoes()
            personagem.retangulo.center=self.procurar_posicao_livre(10,6)
            self.avisar('Mudou de andar no hospital.')
        else:
            self.avisar('Interação: '+(acao or 'objeto'))
        return False
