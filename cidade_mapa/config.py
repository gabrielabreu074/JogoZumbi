"""Configuração central do motor de mundo em chunks para Pygame normal."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
TELA_LARGURA = 1280
TELA_ALTURA = 720
FPS = 60
TILE = 256                   # resolução real da textura
CHUNK_TILES = 16             # 16x16 tiles por arquivo TMX
CHUNK_PX = TILE * CHUNK_TILES
MUNDO_LARGURA = 384          # 24 chunks
MUNDO_ALTURA = 224           # 14 chunks
CHUNKS_X = MUNDO_LARGURA // CHUNK_TILES
CHUNKS_Y = MUNDO_ALTURA // CHUNK_TILES
ZOOM_INICIAL = 0.28         # tile 256 aparece com ~72px na tela; visual equilibrado
VELOCIDADE = 620            # velocidade em pixels de mundo por segundo
PASTA_CHUNKS = RAIZ / 'mapas' / 'chunks'
PASTA_INTERIORES = RAIZ / 'mapas' / 'interiores'
TILESET_PNG = RAIZ / 'assets' / 'tilesets' / 'apocalipse_256.png'
SAVE_JSON = RAIZ / 'saves' / 'save_1.json'

# IDs são IDs do TILESET (começam em 0). O TMX utiliza gid=id+1.
T = {
'grama':0,'grama_seca':1,'terra':2,'asfalto':3,'asfalto_rachado':4,'calcada':5,
'agua':6,'praia':7,'ponte':8,'faixa_h':9,'faixa_v':10,'piso_madeira':11,
'piso_hospital':12,'piso_industrial':13,'piso_xadrez':14,'parede_tijolo':15,
'parede_azul':16,'parede_verde':17,'parede_amarela':18,'parede_cinza':19,
'parede_metal':20,'parede_madeira':21,'janela':22,'porta_entrada':23,
'porta_trancada':24,'arvore_verde':25,'arvore_laranja':26,'arvore_seca':27,
'arbusto':28,'rocha':29,'carro_vermelho':30,'carro_cinza':31,'cama':32,
'sofa':33,'mesa':34,'estante':35,'armario':36,'gerador':37,'arquivo':38,
'escrivaninha':39,'leito_hospital':40,'bomba_gasolina':41,'caixa':42,
'entulho':43,'poste':44,'tubo':45,'armario_aberto':46,'porta_aberta':47,
'chave':48,'escada':49,'barco':50,'barraca':51,'lixo':52,'placa_hospital':53,
'placa_policia':54,'placa_escola':55,'placa_loja':56,'prateleira_comida':57,
'fogao':58,'cadeira':59,'grama_flores':60,'areia':61,'guarda_corpo':62,
'cofre':63,
}
# Água, árvores, carros, paredes, móveis e demais objetos sólidos.
SOLIDOS = {6,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,
           35,36,37,38,39,40,41,42,43,44,45,46,50,51,52,57,58,59,62,63}
