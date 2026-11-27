"""Chunks em memória sob demanda, descarte LRU, colisões e objetos próximos."""
import math
from collections import OrderedDict
from pathlib import Path
import pygame
from .config import *
from .tmx_loader import TmxMap

class ChunkManager:
    def __init__(self,max_cache=25):
        self.cache=OrderedDict()
        self.max_cache=max_cache
        self.carregados_total=0
        self.last_loaded=[]

    def get_chunk(self,cx,cy):
        if not (0<=cx<CHUNKS_X and 0<=cy<CHUNKS_Y):return None
        key=(cx,cy)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        f=PASTA_CHUNKS/f'chunk_{cx:02}_{cy:02}.tmx'
        if not f.exists():return None
        chunk=TmxMap(f)
        self.cache[key]=chunk
        self.carregados_total+=1
        while len(self.cache)>self.max_cache:self.cache.popitem(last=False)
        return chunk

    def prepare_visible(self,camera,screen_size,zoom):
        sw,sh=screen_size
        l=max(0,int(camera[0]//CHUNK_PX)-1); t=max(0,int(camera[1]//CHUNK_PX)-1)
        r=min(CHUNKS_X-1,int((camera[0]+sw/zoom)//CHUNK_PX)+1)
        b=min(CHUNKS_Y-1,int((camera[1]+sh/zoom)//CHUNK_PX)+1)
        keys=[]
        for cy in range(t,b+1):
            for cx in range(l,r+1):
                if self.get_chunk(cx,cy) is not None:keys.append((cx,cy))
        self.last_loaded=keys
        return keys

    def ids(self,x,y):
        if not (0<=x<MUNDO_LARGURA and 0<=y<MUNDO_ALTURA):
            return T['agua'],None,None
        cx,cy=x//CHUNK_TILES,y//CHUNK_TILES
        m=self.get_chunk(cx,cy)
        if not m:return T['agua'],None,None
        return m.ids(x%CHUNK_TILES,y%CHUNK_TILES)

    def action_at(self,x,y):
        if not (0<=x<MUNDO_LARGURA and 0<=y<MUNDO_ALTURA):return None
        m=self.get_chunk(x//CHUNK_TILES,y//CHUNK_TILES)
        return m.actions_by_tile.get((x%CHUNK_TILES,y%CHUNK_TILES)) if m else None

    def is_solid(self,x,y,flags):
        if not (0<=x<MUNDO_LARGURA and 0<=y<MUNDO_ALTURA):return True
        cx,cy=x//CHUNK_TILES,y//CHUNK_TILES
        m=self.get_chunk(cx,cy)
        if m is None:return True
        return m.is_blocked(x%CHUNK_TILES,y%CHUNK_TILES,flags)

    def nearby(self,wx,wy,reach=340):
        """Busca objetos dos chunks próximos; retorna (dist,obj,world_x,world_y,group)."""
        cx=int(wx//CHUNK_PX);cy=int(wy//CHUNK_PX)
        best=[]
        for yy in range(max(0,cy-1),min(CHUNKS_Y,cy+2)):
            for xx in range(max(0,cx-1),min(CHUNKS_X,cx+2)):
                m=self.get_chunk(xx,yy)
                if m is None:continue
                for group in ('Portais','Interacoes'):
                    for obj in m.objects.get(group,[]):
                        ox=xx*CHUNK_PX+obj['x']+obj['width']/2
                        oy=yy*CHUNK_PX+obj['y']+obj['height']/2
                        d=math.hypot(ox-wx,oy-wy)
                        if d<=reach:best.append((d,obj,ox,oy,group))
        return sorted(best,key=lambda value:value[0])

class InteriorArea:
    def __init__(self,filename):
        self.filename=filename
        self.tmx=TmxMap(PASTA_INTERIORES/filename)
        self.width=self.tmx.width;self.height=self.tmx.height

    def ids(self,x,y):
        if 0<=x<self.width and 0<=y<self.height:return self.tmx.ids(x,y)
        return T['parede_cinza'],None,None

    def action_at(self,x,y):
        return self.tmx.actions_by_tile.get((x,y))

    def is_solid(self,x,y,flags):
        if not (0<=x<self.width and 0<=y<self.height):return True
        return self.tmx.is_blocked(x,y,flags,True)

    def nearby(self,wx,wy,reach=340):
        found=[]
        for group in ('Portais','Interacoes'):
            for obj in self.tmx.objects.get(group,[]):
                ox=obj['x']+obj['width']/2;oy=obj['y']+obj['height']/2
                d=math.hypot(ox-wx,oy-wy)
                if d<=reach:found.append((d,obj,ox,oy,group))
        return sorted(found,key=lambda value:value[0])
