"""Companion home: top-centred room, real mascot recall, collapse and width controls."""
import a11y
import sys
from PyQt6.QtCore import Qt,QRectF
from PyQt6.QtGui import QPainter,QColor,QLinearGradient,QPen
from PyQt6.QtWidgets import QApplication,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QComboBox,QProgressBar
from mascot_catalog import MascotSelection
from mascot_art import draw_body
from home_layout import home_rect
from bubble_layout import home_top_offset
from preferences import load,save
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())

class Room(QWidget):
    def __init__(self,selection):
        super().__init__();self.selection=selection;self.food_count=4;self.setMinimumHeight(90)
        _apply_font(self,_load_language());_apply_direction(self,_load_language())
        a11y.label_controls(self)

    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self.width()/600,self.height()/120)
        g=QLinearGradient(0,0,0,120);g.setColorAt(0,QColor("#42376a"));g.setColorAt(1,QColor("#181d36"))
        p.setPen(QPen(QColor("#8d7ddc"),2));p.setBrush(g);p.drawRoundedRect(QRectF(2,2,596,116),22,22)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#665084"));p.drawRoundedRect(QRectF(12,91,576,18),9,9)
        # Bed and pillow.
        p.setBrush(QColor("#946bb9"));p.drawRoundedRect(QRectF(33,68,140,26),12,12)
        p.setBrush(QColor("#c7b7ec"));p.drawRoundedRect(QRectF(42,58,43,24),10,10)
        # Window and stars.
        p.setBrush(QColor("#142543"));p.drawRoundedRect(QRectF(212,10,174,78),22,22)
        p.setPen(QColor("#f2dca3"));p.drawText(QRectF(212,10,174,60),Qt.AlignmentFlag.AlignCenter,"✦    ☾    ✦")
        # Virtual food bowl reflects the remaining basket.
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor("#e8aa68"));p.drawRoundedRect(QRectF(451,69,100,24),10,10)
        p.setBrush(QColor("#8e5739"));p.drawEllipse(QRectF(451,63,100,17))
        p.setBrush(QColor("#ffd58b"))
        for x in (467,486,505,525)[:self.food_count]:p.drawEllipse(QRectF(x,66,11,8))
        p.end()

class MascotHome(QWidget):
    def __init__(self,mascot=None):
        super().__init__(None,Qt.WindowType.Tool|Qt.WindowType.FramelessWindowHint|Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowTitle(_t("Abshdy — Home"));self.mascot=mascot
        self.prefs=load();self.collapsed=False
        self.setStyleSheet("QWidget{background:#202746;color:#f3ecff;} QPushButton,QComboBox{background:#4d4680;border:1px solid #8d7ddc;border-radius:7px;padding:5px;}")
        layout=QVBoxLayout(self);layout.setContentsMargins(8,4,8,4);layout.setSpacing(2)
        bar=QHBoxLayout();layout.addLayout(bar)
        self.title=QLabel(_t("Abshdy Home"));bar.addWidget(self.title);bar.addStretch()
        self.width_choice=QComboBox()
        for percent in (30,40,50,60,75):self.width_choice.addItem(str(percent)+"%",percent)
        self.width_choice.setCurrentIndex(self.width_choice.findData(self.prefs["home_width"]))
        self.width_choice.currentIndexChanged.connect(self.change_width);bar.addWidget(self.width_choice)
        self.recall_button=QPushButton(_t("Come home"));self.recall_button.clicked.connect(self.recall);bar.addWidget(self.recall_button)
        self.fold_button=QPushButton(_t("Collapse"));self.fold_button.clicked.connect(self.toggle);bar.addWidget(self.fold_button)
        self.room=Room(MascotSelection(self.prefs["mascot_species"],self.prefs["mascot_form"]));layout.addWidget(self.room)
        self.food_controls=QWidget();food=QHBoxLayout(self.food_controls);food.setContentsMargins(0,0,0,0)
        self.hunger=QProgressBar();self.hunger.setRange(0,100);self.hunger.setFormat("Fullness %p%");food.addWidget(self.hunger)
        self.feed_button=QPushButton(_t("Feed snack"));self.feed_button.clicked.connect(self.feed);food.addWidget(self.feed_button)
        self.refill_button=QPushButton(_t("Refill bowl"));self.refill_button.clicked.connect(self.refill);food.addWidget(self.refill_button)
        layout.addWidget(self.food_controls)
        self.refresh_food()
        self.recall_button.setEnabled(mascot is not None)
        self.place()
        a11y.label_controls(self)
    def place(self):
        screen=self.screen() or QApplication.primaryScreen()
        if screen is None:return
        g=screen.availableGeometry()
        x,y,w,h=home_rect(g.x(),g.y(),g.width(),g.height(),self.width_choice.currentData()/100,self.collapsed,home_top_offset())
        self.setFixedSize(w,h);self.move(x,y)
    def refresh_food(self):
        if self.mascot is None:
            self.feed_button.setEnabled(False);self.refill_button.setEnabled(False);return
        n=self.mascot.nutrition
        self.hunger.setValue(round(n.fullness))
        self.hunger.setToolTip(n.label)
        self.feed_button.setEnabled(n.basket>0 and n.fullness<95 and not self.mascot.feedback_until)
        self.refill_button.setEnabled(n.basket<4)
        if self.room.food_count!=n.basket:
            self.room.food_count=n.basket;self.room.update()
    def feed(self):
        if self.mascot is not None:self.mascot.feed_virtual();self.refresh_food()
    def refill(self):
        if self.mascot is not None:self.mascot.nutrition.refill();self.refresh_food()
    def change_width(self,*_):
        prefs=load();prefs["home_width"]=self.width_choice.currentData();save(prefs);self.place()
    def toggle(self):
        self.collapsed=not self.collapsed;self.room.setVisible(not self.collapsed);self.food_controls.setVisible(not self.collapsed)
        self.fold_button.setText("Expand" if self.collapsed else _t("Collapse"));self.place()
    def recall(self):
        if self.mascot is None:return
        if self.collapsed:self.toggle()
        screen=self.screen() or QApplication.primaryScreen()
        if screen is None:return
        g=screen.availableGeometry()
        x=self.x()+(self.width()-self.mascot.width())//2
        y=self.y()+self.height()-self.mascot.height()
        self.mascot.state.x=max(0,x-g.x());self.mascot.state.y=max(0,y-g.y())
        self.mascot.state.paused=True;self.mascot.move(x,y);self.mascot.show();self.mascot.raise_()
        self.title.setText("Abshdy Home — resting")
    def closeEvent(self,event):
        # Closing the home must not terminate or delete the companion.
        if self.mascot is not None:self.mascot.home=None
        super().closeEvent(event)
