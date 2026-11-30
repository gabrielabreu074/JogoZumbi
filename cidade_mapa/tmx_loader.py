"""Leitor TMX enxuto: camadas CSV, propriedades e grupos de objetos.
Não exige pytmx; compatível com pygame comum. Respeita GID vazio e flip horizontal/vertical.
Para tiles girados/diagonais, não use no editor: o exemplo só suporta flip H/V.
"""
from pathlib import Path
from xml.etree import ElementTree as ET

from .config import SOLIDOS, TILE, T

GID_MASK=0x1FFFFFFF
FLIP_H=0x80000000
FLIP_V=0x40000000
FLIP_D=0x20000000

class TmxMap:
    def __init__(self,path):
        path=Path(path)
        root=ET.parse(path).getroot()
        self.width=int(root.attrib['width']);self.height=int(root.attrib['height'])
        if int(root.attrib['tilewidth'])!=TILE or int(root.attrib['tileheight'])!=TILE:
            raise ValueError(f'{path.name}: tile deve ser {TILE}x{TILE}.')
        self.layers={}
        for layer in root.findall('layer'):
            data=layer.find('data')
            if data is None or data.attrib.get('encoding')!='csv':continue
            values=[int(s) for s in data.text.replace('\n','').split(',') if s.strip()]
            if len(values)!=self.width*self.height:
                raise ValueError(f'Camada {layer.attrib["name"]}: {len(values)} células, esperado {self.width*self.height}')
            self.layers[layer.attrib['name']]=values
        self.objects={}
        for group in root.findall('objectgroup'):
            items=[]
            for o in group.findall('object'):
                props={p.attrib['name']:p.attrib.get('value',p.text or '')
                       for p in (o.find('properties') or [])}
                items.append({'x':float(o.attrib['x']),'y':float(o.attrib['y']),
                              'width':float(o.attrib.get('width','0')),
                              'height':float(o.attrib.get('height','0')),
                              'props':props})
            self.objects[group.attrib['name']]=items
        self.actions_by_tile={}
        for o in self.objects.get('Interacoes',[]):
            self.actions_by_tile[(int(o['x']//TILE),int(o['y']//TILE))]=o['props']

    def gid(self,layer,x,y):
        if not (0<=x<self.width and 0<=y<self.height):return 0
        values=self.layers.get(layer)
        return values[y*self.width+x] if values is not None else 0

    def ids(self,x,y):
        def tid(layer):
            n=self.gid(layer,x,y)&GID_MASK
            return n-1 if n else None
        return tid('Terreno'),tid('Estruturas'),tid('Objetos')

    def is_blocked(self,x,y,flags=None,interior=False):
        ids=self.ids(x,y)
        if interior and ids[2]==T['porta_trancada'] and flags and flags.get('arsenal_aberto'):
            return False
        return any(t in SOLIDOS for t in ids if t is not None)
