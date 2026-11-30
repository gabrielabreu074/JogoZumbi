"""Carrega o atlas com tiles verdadeiros de 256x256 e escala só na hora de exibir."""
import pygame

from .config import TILE, TILESET_PNG


class TileAtlas:
    def __init__(self):
        sheet=pygame.image.load(str(TILESET_PNG)).convert_alpha()
        self.original={tid:sheet.subsurface(pygame.Rect((tid%8)*TILE,(tid//8)*TILE,TILE,TILE)).copy()
                       for tid in range(64)}
        self.scale_cache={}

    def get(self,tid,zoom):
        if tid is None:return None
        if zoom==1.0:return self.original[tid]
        key=(tid,int(round(zoom*100))) # noqa: RUF046
        cached=self.scale_cache.get(key)
        if cached is None:
            size=max(1,round(TILE*zoom))
            cached=pygame.transform.smoothscale(self.original[tid],(size,size))
            if len(self.scale_cache)>200:self.scale_cache.clear()
            self.scale_cache[key]=cached
        return cached
