"""Procedural 2.5D companion artwork; shared animation geometry for every species."""
from PyQt6.QtCore import Qt,QRectF,QPointF
from PyQt6.QtGui import QColor,QPen,QBrush,QRadialGradient,QPainterPath,QPolygonF,QFont

def ellipse(p,x,y,w,h,c):
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(c));p.drawEllipse(QRectF(x,y,w,h))

def shape(p,points,c):
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(c));p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in points]))

def draw_body(p,selection,look=(0.0,0.0),sleeping=False,private=False):
    species=selection.species;form=selection.form
    primary=QColor(selection.character.primary);accent=QColor(selection.character.accent)
    if private:primary=QColor('#30313b');accent=QColor('#858195')
    ellipse(p,17,79,63,9,"#440c1029")
    if species=="turtle":
        ellipse(p,12,43,73,38,primary.darker(155))
        ellipse(p,15,46,66,30,primary)
        for x in (22,42,62):
            ellipse(p,x,52,14,18,primary.darker(125))
        for x in (13,66):ellipse(p,x,69,17,14,accent)
    else:
        ellipse(p,20,48,58,35,primary.darker(125))
        for x in (24,55):ellipse(p,x,69,18,15,accent)
        if species in ("wolf","white_tiger","husky","white_cat","bat"):
            shape(p,[(22,34),(18,7),(38,20)],primary.darker(110))
            shape(p,[(58,20),(78,7),(74,34)],primary.darker(110))
            shape(p,[(24,25),(23,13),(34,23)],accent)
            shape(p,[(62,23),(73,13),(72,25)],accent)
        else:
            for x in (17,63):
                ellipse(p,x,13,17,17,primary.darker(150))
                ellipse(p,x+4,17,9,9,accent)
    gradient=QRadialGradient(QPointF(38,28),48)
    gradient.setColorAt(0,primary.lighter(145));gradient.setColorAt(0.6,primary);gradient.setColorAt(1,primary.darker(165))
    p.setPen(Qt.PenStyle.NoPen);p.setBrush(QBrush(gradient));p.drawRoundedRect(QRectF(17,23,62,43),18,18)
    if species=="tiger":
        for x,d in [(21,1),(75,-1)]:
            for y in (30,39,48):shape(p,[(x,y),(x+13*d,y+4),(x,y+7)],"#573046")
        shape(p,[(38,24),(48,35),(58,24)],"#573046")
    if species in ("husky","wolf"):
        shape(p,[(20,45),(47,59),(76,45),(68,62),(27,62)],accent)
    elif species!="turtle":
        ellipse(p,32,47,32,17,accent)
    if form=="android" or private:
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#202748"));p.drawRoundedRect(QRectF(23,31,50,28),11,11)
        ellipse(p,45,16,6,6,"#78eeec")
        eyes="#d2c4ef" if private else "#78eeec"
    else:
        eyes="#24263c"
    for x in (34,54):
        dx=max(-1,min(1,look[0]))*2;dy=max(-1,min(1,look[1]))*2
        if sleeping:
            p.setPen(QPen(QColor(eyes),2));p.drawLine(x,43,x+9,43)
        else:
            ellipse(p,x,37,9,12,eyes)
            ellipse(p,x+2+dx,40+dy,3,4,"#ffffff")
    if not private and form in ("android","gaming","coding"):
        ellipse(p,13,36,12,17,"#30334f");ellipse(p,71,36,12,17,"#30334f")
        glow={"android":"#80eddd","gaming":"#f675fc","coding":"#68b8ff"}[form]
        ellipse(p,16,40,6,9,glow);ellipse(p,74,40,6,9,glow)
        if form=="gaming":
            p.setPen(QPen(QColor(glow),2));p.setBrush(Qt.BrushStyle.NoBrush);p.drawRoundedRect(QRectF(27,33,42,20),7,7)
        if form=="coding":
            p.setPen(QColor(glow));p.setFont(QFont("Sans Serif",8));p.drawText(QRectF(32,65,32,13),Qt.AlignmentFlag.AlignCenter,"</>")
    return "#d2c4ef" if private else "#78eeec" if form=="android" else "#382841"
