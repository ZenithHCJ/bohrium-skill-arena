"""Original schematic marks, one normalized polyline set for SVG and draw.io."""
from math import cos,sin,pi
import base64,zlib
from urllib.parse import quote
import xml.etree.ElementTree as ET


def ring(x,y,r,yr=None):
    return [(round(x+r*cos(i*pi/16),3),round(y+(yr or r)*sin(i*pi/16),3)) for i in range(33)]


def rect(x,y,w,h):
    return [(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]


def glyph(name):
    casing=ring(20,20,16)
    tube=[(1,20),(39,20)]
    rotor=[ring(x,y,3.2) for x,y in [(20,11),(12,25),(28,25)]]
    marks={
        'pair':[rect(4,3,11,34),rect(25,3,11,34),[(4,27),(15,13)],[(25,27),(36,13)],[(25,34),(36,20)]],
        'minus':[casing,[(10,20),(30,20)]],
        'curved':[[(21,2),(15,10),(13,20),(15,30),(21,38)],[(15,2),(9,10),(7,20),(9,30),(15,38)]],
        'flat':[[(20,2),(26,38)],[(14,2),(20,38)]],

        'joint':[casing,[(12,14),(28,14)],[(20,6),(20,22)],[(12,28),(28,28)]],
        'input':[[(1,12),(25,12),(25,4),(39,20),(25,36),(25,28),(1,28),(1,12)]],
        'piezo_mirror':[[(4,36),(36,4)],[(9,38),(38,9)],[(19,29),(24,34),(24,24),(34,24),(29,19)]],
        'delay':[tube,[(4,16),(4,4),(36,4),(36,16)],[(4,24),(4,36),(36,36),(36,24)]],

        'pbs':[rect(3,3,34,34),[(3,37),(37,3)],[(7,9),(18,9)],[(12,4),(12,14)],ring(29,29,3)],
        'lens':[ring(20,20,7,18),tube],
        'hwp':[rect(12,2,16,36),[(12,27),(28,12)],[(12,33),(28,18)]],
        'qwp':[rect(12,2,16,36),[(12,30),(28,14)]],
        'crystal':[rect(2,10,36,20),*([ (i,10),(i,30)] for i in range(6,38,5))],
        'opo':[rect(10,13,20,14),[(2,4),(6,20),(2,36)],[(38,4),(34,20),(38,36)],tube],
        'dichroic':[[(3,34),(34,3)],[(6,37),(37,6)],tube,[(20,20),(20,2)]],
        'bandpass':[rect(13,2,14,36),*([(13,y),(27,y-7)] for y in range(10,39,7))],
        'pzt':[rect(4,3,6,34),rect(10,9,26,22),[(10,20),(16,12),(23,27),(30,12),(36,20)]],
        'bd':[rect(4,6,32,28),tube,[(4,20),(23,11),(39,11)]],
        'hd':[[(3,6),(13,6),(13,15),(3,15)],[(3,25),(13,25),(13,34),(3,34)],[(13,10),(23,10),(23,30),(13,30)],ring(30,20,7),[(26,20),(34,20)]],
        'chip':[rect(1,4,38,32),[(1,9),(10,9),(16,18),(24,18),(30,9),(39,9)],[(1,31),(10,31),(16,22),(24,22),(30,31),(39,31)]],
        'amp':[[(4,4),(36,20),(4,36),(4,4)]],
        'scope':[rect(1,4,38,32),[(4,25),(12,25),(16,17),(19,25),(24,9),(28,25),(36,25)]],
        'phase':[casing,[(8,20),(14,12),(25,28),(32,20)]],
        'coinc':[[(4,4),(20,4),(30,8),(36,20),(30,32),(20,36),(4,36),(4,4)]],
        'cavity':[[(5,2),(9,20),(5,38)],[(35,2),(31,20),(35,38)],tube],

        'pump':[casing,[(13,9),(32,20),(13,31),(13,9)]],
        'roller':[casing,[(7,23),(8,15),(13,9),(19,7),(25,8),(31,14),(33,23)],*rotor],
        'compressor':[casing,[(10,8),(34,16)],[(10,32),(34,24)]],
        'valve':[[(3,8),(37,32),(37,8),(3,32),(3,8)],[(20,20),(20,4)],[(14,4),(26,4)]],
        'exchanger':[casing,[(4,20),(10,20),(15,11),(24,29),(29,20),(36,20)],[(20,4),(20,9)],[(20,31),(20,36)]],
        'tank':[[(6,7),(6,34),(34,34),(34,7)],[(7,18),(13,16),(20,19),(26,16),(33,18)],[(8,29),(32,29)]],
        'stirred':[[(5,7),(5,35),(35,35),(35,7)],[(6,17),(34,17)],rect(12,27,16,4),[(11,39),(29,39)]],
        'filter':[rect(5,6,30,28),[(6,33),(34,7)],[(9,12),(12,12)],[(25,28),(28,28)]],
        'membrane':[rect(2,5,36,30),[(3,18),(37,18)],[(3,22),(37,22)],*([ (x,18),(x+3,22)] for x in range(4,35,5))],
        'meter':[casing,[(20,21),(29,12)],ring(20,21,2),[(11,12),(13,14)],[(20,8),(20,11)]],
        'sensor':[ring(20,30,6),[(17,24),(17,5),(23,5),(23,24)],[(20,30),(20,14)],[(27,9),(33,9)],[(27,16),(31,16)]],
        'balance':[rect(4,24,32,12),[(6,15),(34,15)],[(20,15),(20,24)],rect(13,27,14,6)],
        'prism':[[(2,34),(20,3),(38,34),(2,34)],[(1,23),(17,23),(34,16)],[(17,23),(37,28)]],
        'aperture':[[(20,2),(20,15)],[(20,25),(20,38)],tube],
        'splitter':[[(4,4),(36,4),(36,36),(4,36),(4,4)],[(4,36),(36,4)]],
        'laser':[[(2,13),(21,13),(21,27),(2,27),(2,13)],[(21,20),(39,20)],[(24,16),(37,10)],[(24,24),(37,30)]],
        'mirror':[[(5,35),(35,5)],*([(j,37-j+5),(j+5,37-j+5)] for j in range(6,35,6))],
        'cell':[[(10,4),(10,36),(30,36),(30,4)],[(11,14),(29,14)],[(2,24),(38,24)]],
        'led':[[(3,22),(9,22),(9,12),(24,22),(9,32),(9,22)],[(24,12),(24,32)],[(24,22),(38,22)],[(22,10),(30,2),(30,7)],[(29,13),(37,5),(37,10)]],
        'detector':[rect(24,5,9,30),[(2,20),(20,20),(15,15)],[(20,20),(15,25)],[(3,9),(20,14)],[(3,31),(20,26)]],
        'logger':[rect(3,5,34,25),[(6,19),(11,19),(15,10),(23,25),(27,16),(34,16)],[(20,30),(20,36)],[(10,36),(30,36)]]
    }
    if name in ('flatR','curvedR'):return [[(40-x,y) for x,y in seq] for seq in marks[name[:-1]]]
    if name=='up':return [[(y,40-x) for x,y in seq] for seq in marks['detector']]
    if name not in marks:
        raise ValueError('Unknown symbol '+name)
    return marks[name]


def stencil(name):
    shape=ET.Element('shape',name=name,w='40',h='40',aspect='fixed',strokewidth='inherit')
    fg=ET.SubElement(shape,'foreground')
    for pts in glyph(name):
        path=ET.SubElement(fg,'path')
        for i,(x,y) in enumerate(pts):
            ET.SubElement(path,'move' if not i else 'line',x=str(x),y=str(y))
        ET.SubElement(fg,'stroke')
    encoded=quote(ET.tostring(shape,encoding='unicode'),safe='').encode()
    c=zlib.compressobj(9,zlib.DEFLATED,-15)
    return 'stencil('+base64.b64encode(c.compress(encoded)+c.flush()).decode()+')'


def place(ax,cells,node,color):
    key=node['id']+'-symbol'
    sx=node['x']-node['w']/2+10
    sy=node['y']-20
    for i,pts in enumerate(glyph(node['symbol'])):
        ax.plot([sx+x for x,y in pts],[sy+y for x,y in pts],color=color,lw=1.9,
                solid_joinstyle='round',solid_capstyle='round',gid=key+'-'+str(i),zorder=2)
    child=ET.SubElement(cells,'mxCell',id=key,parent=node['id'],vertex='1',connectable='0',
        style='shape='+stencil(node['symbol'])+';strokeColor='+color+';strokeWidth=1.9;fillColor=none;')
    ET.SubElement(child,'mxGeometry',x='10',y=str(node['h']/2-20),width='40',height='40',**{'as':'geometry'})
