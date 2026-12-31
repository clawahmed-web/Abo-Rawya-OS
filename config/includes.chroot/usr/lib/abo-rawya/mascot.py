import sys
import time
import math
import shutil
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QRectF, QProcess
from PyQt6.QtGui import QColor, QPainter, QPen, QCursor
from PyQt6.QtWidgets import QApplication, QWidget, QMenu, QMessageBox
from mascot_state import MascotState
from reader_window import ReaderWindow
from trash_window import TrashWindow
from preferences import load,save
from file_manager import launch_plan as file_manager_plan
from mascot_catalog import MascotSelection
from mascot_art import draw_body
import mascot_assets
import liveness
from mascot_home import MascotHome
from bubble import Island
import island_windows
from proximity import Proximity
from cursor_play import CursorPlay
from nutrition import Nutrition
from feeding_animation import sample, DURATION
from rest import Rest
from idle_pose import idle_pose
from depth_pose import depth_pose
from behavior_rules import Behavior
from signature_motion import PROFILES,sample as signature_pose
from companion_events import Activity,decide
from media_motion import dance_pose
from media_status import parse_status

class Mascot(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Abshdy Mascot")
        self.prefs=load()
        self.selection=MascotSelection(self.prefs['mascot_species'],self.prefs['mascot_form'])
        self.setFixedSize(self.prefs['mascot_size'],self.prefs['mascot_size'])
        self.state=MascotState(vx=90*self.prefs['mascot_speed'],vy=55*self.prefs['mascot_speed'],reduced_motion=self.prefs['reduced_motion'])
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(50)
        self.setAcceptDrops(True)
        self.child_windows=[]
        self.home=None
        self.island=None
        self.standalone_home=None
        self.proximity=Proximity()
        self.play=CursorPlay()
        self.nutrition=Nutrition()
        self.behavior=Behavior.from_dict(self.prefs['behavior'])
        self.rest=Rest(threshold=self.behavior.idle_seconds)
        self.auto_sleep=self.prefs['auto_sleep']
        self.manual_sleep=False
        self.cursor_reactions=self.prefs['cursor_reactions']
        self.feedback_start=0.0
        self.feedback_until=0.0
        self.feedback_message=''
        self.signature_start=None
        self.activity=Activity()
        self.activity_started=time.monotonic()
        self.auto_media=False
        self.media_process=QProcess(self)
        self.media_process.finished.connect(self.media_finished)
        self.media_process.errorOccurred.connect(self.media_error)
        self.media_timeout=QTimer(self);self.media_timeout.setSingleShot(True);self.media_timeout.timeout.connect(self.media_process.kill)
        self.media_timer=QTimer(self);self.media_timer.setInterval(3000);self.media_timer.timeout.connect(self.poll_media)
        self.setToolTip("Abshdy — right-click for controls")
    def tick(self):
        screen=QApplication.primaryScreen()
        if not screen: return
        g=screen.availableGeometry()
        if self.feedback_until and time.monotonic()>=self.feedback_until:
            self.feedback_until=0.0
            self.state.set_mood('happy')
            self.feedback_message=''
            self.setToolTip('Abshdy — right-click for controls')
        self.nutrition.advance(.05)
        if self.home is not None:
            refresh=getattr(self.home,'refresh_food',None) or getattr(self.home,'refresh_home',None)
            if refresh is not None:refresh()
        pos=QCursor.pos()
        self.update_rest(pos,.05)
        self.advance_play(g,pos,.05)
        self.update()
    def update_rest(self,pos,dt):
        was=self.rest.sleeping
        media_active=(self.current_reaction().mode in ('movie','music') and not self.manual_sleep)
        asleep=self.rest.update(dt,(pos.x(),pos.y()),bool(self.feedback_until) or media_active,
                                self.auto_sleep or self.manual_sleep)
        if asleep and not was:self.play.reset();self.proximity.reset();self.signature_start=None
        if asleep:self.state.set_mood("sleeping")
        elif was:
            self.manual_sleep=False
            if self.state.mood=="sleeping":self.state.set_mood("happy")
        return asleep
    def toggle_sleep(self):
        if self.feedback_until:return False
        if self.rest.sleeping:
            self.rest.wake();self.manual_sleep=False;self.state.set_mood("happy")
        else:
            self.signature_start=None;self.rest.sleep();self.manual_sleep=True;self.play.reset();self.proximity.reset();self.state.set_mood("sleeping")
        self.update()
        return True
    def toggle_auto_media(self,enabled):
        was_enabled=self.auto_media
        self.auto_media=bool(enabled)
        if enabled:self.media_timer.start();self.poll_media()
        else:
            self.media_timer.stop();self.media_timeout.stop()
            if self.media_process.state()!=QProcess.ProcessState.NotRunning:self.media_process.kill()
            if was_enabled and not (self.activity.private or self.activity.gaming or self.activity.video):self.apply_media_playing(False)
    def poll_media(self):
        if not self.auto_media or self.activity.private or self.activity.gaming or self.activity.video:return
        if self.media_process.state()!=QProcess.ProcessState.NotRunning:return
        tool=shutil.which('playerctl')
        if not tool:self.apply_media_playing(False);return
        self.media_timeout.start(2000);self.media_process.start(tool,['--all-players','status'])
    def media_error(self,error):
        self.media_timeout.stop()
        if self.auto_media and not (self.activity.private or self.activity.gaming or self.activity.video):self.set_activity(Activity())
    def media_finished(self,code,status):
        self.media_timeout.stop()
        data=bytes(self.media_process.readAllStandardOutput()).decode('utf-8','replace')
        if self.auto_media and not (self.activity.private or self.activity.gaming or self.activity.video):
            self.apply_media_playing(code==0 and status==QProcess.ExitStatus.NormalExit and parse_status(data))
    def apply_media_playing(self,playing):
        from dataclasses import replace
        return self.set_activity(replace(self.activity,music=bool(playing)))
    def select_activity(self,mode):
        if mode not in ('normal','gaming','private','video','music'):raise ValueError('Unknown activity mode')
        self.toggle_auto_media(False)
        return self.set_activity(Activity(**({mode:True} if mode!='normal' else {})))
    def set_activity(self,activity):
        if activity!=self.activity:self.activity_started=time.monotonic()
        self.activity=activity;reaction=self.current_reaction()
        if not reaction.animated:self.signature_start=None;self.play.reset()
        self.update();return reaction
    def current_reaction(self):
        from dataclasses import replace
        return decide(replace(self.activity,paused=self.activity.paused or self.state.paused,reduced_motion=self.activity.reduced_motion or self.state.reduced_motion))
    def start_signature(self):
        if self.rest.sleeping or self.feedback_until or not self.current_reaction().animated:return False
        self.play.reset();self.signature_start=time.monotonic();self.update();return True
    def advance_play(self,g,pos,dt):
        if not self.current_reaction().animated:
            self.play.reset();self.proximity.reset();self.signature_start=None
            if self.state.mood=="surprised":self.state.set_mood("happy")
            return self.play.mode
        if self.rest.sleeping:
            self.play.reset();self.signature_start=None;return self.play.mode
        if self.signature_start is not None:
            if self.state.paused or self.state.reduced_motion or self.feedback_until or time.monotonic()-self.signature_start>=PROFILES[self.selection.species].duration:
                self.signature_start=None
            else:return self.play.mode
        if self.current_reaction().mode in ('movie','music') and not self.feedback_until:
            self.play.reset();self.proximity.reset();return self.play.mode
        near=self.observe_cursor(pos)
        enabled=(self.behavior.play_mode!="off" and self.cursor_reactions and not self.state.paused and not self.state.reduced_motion
                 and not self.feedback_until and self.state.mood in ("happy","surprised"))
        home=None
        if self.home is not None and self.home.isVisible() and not getattr(self.home,'collapsed',False):
            home=(self.home.x()+(self.home.width()-self.width())/2-g.x(),
                  self.home.y()+self.home.height()-self.height()-g.y())
        if self.play.mode=="idle" and self.behavior.play_mode in ("flee","chase"):self.play.next_mode=self.behavior.play_mode
        x,y,active=self.play.step(dt,self.state.x,self.state.y,pos.x()-g.x(),pos.y()-g.y(),
                                  g.width(),g.height(),self.width(),near,enabled,home)
        if active:self.state.x,self.state.y=x,y
        else:x,y=self.state.step(dt,g.width(),g.height(),self.width())
        self.move(g.x()+round(x),g.y()+round(y))
import time
import math
import shutil
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QRectF, QProcess
from PyQt6.QtGui import QColor, QPainter, QPen, QCursor
from PyQt6.QtWidgets import QApplication, QWidget, QMenu, QMessageBox
from mascot_state import MascotState
from reader_window import ReaderWindow
from trash_window import TrashWindow
from preferences import load,save
from file_manager import launch_plan as file_manager_plan
from mascot_catalog import MascotSelection
from mascot_art import draw_body
import mascot_assets
import liveness
from mascot_home import MascotHome
from bubble import Island
import island_windows
from proximity import Proximity
from cursor_play import CursorPlay
from nutrition import Nutrition
from feeding_animation import sample, DURATION
from rest import Rest
from idle_pose import idle_pose
from depth_pose import depth_pose
from behavior_rules import Behavior
from signature_motion import PROFILES,sample as signature_pose
from companion_events import Activity,decide
from media_motion import dance_pose
from media_status import parse_status
import mascot_drop
import drop_consent

# A drop answer carries the policy's own mood; the widget has its own small set.
DROP_MOODS={mascot_drop.MOOD_PREVIEW:"busy",mascot_drop.MOOD_READ:"reading",
            mascot_drop.MOOD_DELETE:"busy",mascot_drop.MOOD_REFUSED:"surprised"}

class Mascot(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Abshdy Mascot")
        self.prefs=load()
        self.selection=MascotSelection(self.prefs['mascot_species'],self.prefs['mascot_form'])
        self.setFixedSize(self.prefs['mascot_size'],self.prefs['mascot_size'])
        self.state=MascotState(vx=90*self.prefs['mascot_speed'],vy=55*self.prefs['mascot_speed'],reduced_motion=self.prefs['reduced_motion'])
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(50)
        self.setAcceptDrops(True)
        self.child_windows=[]
        self.home=None
        self.island=None
        self.standalone_home=None
        self.proximity=Proximity()
        self.play=CursorPlay()
        self.nutrition=Nutrition()
        self.behavior=Behavior.from_dict(self.prefs['behavior'])
        self.rest=Rest(threshold=self.behavior.idle_seconds)
        self.auto_sleep=self.prefs['auto_sleep']
        self.manual_sleep=False
        self.cursor_reactions=self.prefs['cursor_reactions']
        self.feedback_start=0.0
        self.feedback_until=0.0
        self.feedback_message=''
        self.signature_start=None
        self.activity=Activity()
        self.activity_started=time.monotonic()
        self.auto_media=False
        self.media_process=QProcess(self)
        self.media_process.finished.connect(self.media_finished)
        self.media_process.errorOccurred.connect(self.media_error)
        self.media_timeout=QTimer(self);self.media_timeout.setSingleShot(True);self.media_timeout.timeout.connect(self.media_process.kill)
        self.media_timer=QTimer(self);self.media_timer.setInterval(3000);self.media_timer.timeout.connect(self.poll_media)
        self.setToolTip("Abshdy — right-click for controls")
    def tick(self):
        screen=QApplication.primaryScreen()
        if not screen: return
        g=screen.availableGeometry()
        if self.feedback_until and time.monotonic()>=self.feedback_until:
            self.feedback_until=0.0
            self.state.set_mood('happy')
            self.feedback_message=''
            self.setToolTip('Abshdy — right-click for controls')
        self.nutrition.advance(.05)
        if self.home is not None:
            refresh=getattr(self.home,'refresh_food',None) or getattr(self.home,'refresh_home',None)
            if refresh is not None:refresh()
        pos=QCursor.pos()
        self.update_rest(pos,.05)
        self.advance_play(g,pos,.05)
        self.update()
    def update_rest(self,pos,dt):
        was=self.rest.sleeping
        media_active=(self.current_reaction().mode in ('movie','music') and not self.manual_sleep)
        asleep=self.rest.update(dt,(pos.x(),pos.y()),bool(self.feedback_until) or media_active,
                                self.auto_sleep or self.manual_sleep)
        if asleep and not was:self.play.reset();self.proximity.reset();self.signature_start=None
        if asleep:self.state.set_mood("sleeping")
        elif was:
            self.manual_sleep=False
            if self.state.mood=="sleeping":self.state.set_mood("happy")
        return asleep
    def toggle_sleep(self):
        if self.feedback_until:return False
        if self.rest.sleeping:
            self.rest.wake();self.manual_sleep=False;self.state.set_mood("happy")
        else:
            self.signature_start=None;self.rest.sleep();self.manual_sleep=True;self.play.reset();self.proximity.reset();self.state.set_mood("sleeping")
        self.update()
        return True
    def toggle_auto_media(self,enabled):
        was_enabled=self.auto_media
        self.auto_media=bool(enabled)
        if enabled:self.media_timer.start();self.poll_media()
        else:
            self.media_timer.stop();self.media_timeout.stop()
            if self.media_process.state()!=QProcess.ProcessState.NotRunning:self.media_process.kill()
            if was_enabled and not (self.activity.private or self.activity.gaming or self.activity.video):self.apply_media_playing(False)
    def poll_media(self):
        if not self.auto_media or self.activity.private or self.activity.gaming or self.activity.video:return
        if self.media_process.state()!=QProcess.ProcessState.NotRunning:return
        tool=shutil.which('playerctl')
        if not tool:self.apply_media_playing(False);return
        self.media_timeout.start(2000);self.media_process.start(tool,['--all-players','status'])
    def media_error(self,error):
        self.media_timeout.stop()
        if self.auto_media and not (self.activity.private or self.activity.gaming or self.activity.video):self.set_activity(Activity())
    def media_finished(self,code,status):
        self.media_timeout.stop()
        data=bytes(self.media_process.readAllStandardOutput()).decode('utf-8','replace')
        if self.auto_media and not (self.activity.private or self.activity.gaming or self.activity.video):
            self.apply_media_playing(code==0 and status==QProcess.ExitStatus.NormalExit and parse_status(data))
    def apply_media_playing(self,playing):
        from dataclasses import replace
        return self.set_activity(replace(self.activity,music=bool(playing)))
    def select_activity(self,mode):
        if mode not in ('normal','gaming','private','video','music'):raise ValueError('Unknown activity mode')
        self.toggle_auto_media(False)
        return self.set_activity(Activity(**({mode:True} if mode!='normal' else {})))
    def set_activity(self,activity):
        if activity!=self.activity:self.activity_started=time.monotonic()
        self.activity=activity;reaction=self.current_reaction()
        if not reaction.animated:self.signature_start=None;self.play.reset()
        self.update();return reaction
    def current_reaction(self):
        from dataclasses import replace
        return decide(replace(self.activity,paused=self.activity.paused or self.state.paused,reduced_motion=self.activity.reduced_motion or self.state.reduced_motion))
    def start_signature(self):
        if self.rest.sleeping or self.feedback_until or not self.current_reaction().animated:return False
        self.play.reset();self.signature_start=time.monotonic();self.update();return True
    def advance_play(self,g,pos,dt):
        if not self.current_reaction().animated:
            self.play.reset();self.proximity.reset();self.signature_start=None
            if self.state.mood=="surprised":self.state.set_mood("happy")
            return self.play.mode
        if self.rest.sleeping:
            self.play.reset();self.signature_start=None;return self.play.mode
        if self.signature_start is not None:
            if self.state.paused or self.state.reduced_motion or self.feedback_until or time.monotonic()-self.signature_start>=PROFILES[self.selection.species].duration:
                self.signature_start=None
            else:return self.play.mode
        if self.current_reaction().mode in ('movie','music') and not self.feedback_until:
            self.play.reset();self.proximity.reset();return self.play.mode
        near=self.observe_cursor(pos)
        enabled=(self.behavior.play_mode!="off" and self.cursor_reactions and not self.state.paused and not self.state.reduced_motion
                 and not self.feedback_until and self.state.mood in ("happy","surprised"))
        home=None
        if self.home is not None and self.home.isVisible() and not getattr(self.home,'collapsed',False):
            home=(self.home.x()+(self.home.width()-self.width())/2-g.x(),
                  self.home.y()+self.home.height()-self.height()-g.y())
        if self.play.mode=="idle" and self.behavior.play_mode in ("flee","chase"):self.play.next_mode=self.behavior.play_mode
        x,y,active=self.play.step(dt,self.state.x,self.state.y,pos.x()-g.x(),pos.y()-g.y(),
                                  g.width(),g.height(),self.width(),near,enabled,home)
        if active:self.state.x,self.state.y=x,y
        else:x,y=self.state.step(dt,g.width(),g.height(),self.width())
        self.move(g.x()+round(x),g.y()+round(y))
        self.perch_on_window(g)
        return self.play.mode
    def observe_cursor(self,pos):
        # Coordinates are read locally; never move or capture the real cursor.
        center=self.mapToGlobal(self.rect().center())
        enabled=self.cursor_reactions and self.current_reaction().animated and not self.feedback_until
        near=self.proximity.update(center.x(),center.y(),pos.x(),pos.y(),self.width(),enabled)
        if self.state.mood in ("happy","surprised"):
            self.state.set_mood("surprised" if near else "happy")
        self.update()
        return near
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Clear to transparent before anything is drawn. Without this the
        # companion's window keeps whatever the buffer held, which on a Wayland
        # session is opaque black: a black square instead of a mascot.
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(),Qt.GlobalColor.transparent)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.scale(self.width()/96,self.height()/96)
        mode=self.play.mode
        if mode=="hidden":
            p.translate(0,48);p.setOpacity(.82)
        elif mode=="flee":
            p.translate(48,48);p.scale(.88,1.10);p.translate(-48,-48)
        elif mode=="grab":
            p.translate(48,48);p.scale(1.10,.90);p.translate(-48,-48)
        breathing,blink=idle_pose(time.monotonic(),not self.current_reaction().animated or not self.behavior.idle_animation,self.rest.sleeping)
        if mode=="idle" and self.state.mood in ("happy","sleeping"):
            p.translate(48,83);p.scale(1,breathing);p.translate(-48,-83)
        if mode=="idle" and self.state.mood=="surprised":
            scale,dx,dy=depth_pose(self.proximity.dx,self.proximity.dy,self.proximity.near,not self.current_reaction().animated)
            p.translate(48+dx,48+dy);p.scale(scale,scale);p.translate(-48,-48)
        if self.signature_start is not None and not self.state.paused and not self.rest.sleeping and not self.feedback_until:
            sig=signature_pose(self.selection.species,time.monotonic()-self.signature_start,self.state.reduced_motion)
            p.translate(48,78-sig.lift);p.rotate(sig.angle);p.scale(sig.scale_x,sig.scale_y);p.translate(-48,-78)
        if self.current_reaction().action=='dance' and not self.rest.sleeping and not self.feedback_until and self.signature_start is None:
            dance=dance_pose(self.selection.species,time.monotonic()-self.activity_started)
            p.translate(48,78-dance.lift);p.rotate(dance.angle);p.scale(dance.scale_x,dance.scale_y);p.translate(-48,-78)
        pose=None
        if self.state.mood=="eating":
            pose=sample(time.monotonic()-self.feedback_start,not self.current_reaction().animated)
            p.translate(48,48);p.scale(pose.sx,pose.sy);p.translate(-48,-48)
        hint=getattr(self,'motion_hint',None)
        walking=hint=='walk' or self.play.mode in ('chase','flee')
        lean,sx,sy,ldx,ldy=(0,1,1,0,0) if self.state.reduced_motion else liveness.pose(time.monotonic(),walking=walking,sleeping=self.rest.sleeping,alert=self.state.mood=="surprised",mode=hint)
        p.translate(48+ldx,90+ldy);p.rotate(lean);p.scale(sx,sy);p.translate(-48,-90)
        private=self.current_reaction().mode=='incognito'
        appearance='incognito' if private else self.selection.form
        artwork=mascot_assets.pixmap(self.selection.species,appearance)
        overlay_shift=0.0
        if artwork is not None:
            p.drawPixmap(QRectF(0,0,96,96),artwork,QRectF(artwork.rect()))
            overlay_shift=mascot_assets.anchor(self.selection.species,appearance)[1]*96+2-56
            mouth=None
        else:
            mouth=draw_body(p,self.selection,private=private,look=(self.proximity.dx,self.proximity.dy),sleeping=(self.rest.sleeping or (blink and self.state.mood=='happy')))
        drawn=artwork is None
        p.save();p.translate(0,overlay_shift)
        p.setPen(QPen(QColor(mouth or "#3a3f52"),2))
        if pose is not None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(mouth or "#3a3f52"))
            height=3+17*pose.mouth
            p.drawEllipse(QRectF(37,56-height/2,22,height))
            p.setBrush(QColor("#ff9eab"))
            for x in (28,60):
                p.drawEllipse(QRectF(x,53,7+5*pose.cheeks,5+4*pose.cheeks))
            if pose.paws:
                p.setBrush(QColor(self.selection.character.accent))
                for x in (pose.food_x-12,pose.food_x+4):
                    p.drawEllipse(QRectF(x,pose.food_y-2,9,12))
            if pose.food_size>0:
                s=pose.food_size
                p.setBrush(QColor("#ffcf76"))
                p.drawRoundedRect(QRectF(pose.food_x-s/2,pose.food_y-s/2,s,s),3,3)
                if self.feedback_message.startswith("Moved to reversible trash"):
                    p.setPen(QPen(QColor("#805634"),1))
                    p.drawLine(int(pose.food_x-s/4),int(pose.food_y),int(pose.food_x+s/4),int(pose.food_y))
        elif self.state.mood=="restoring":
            q=1 if not self.current_reaction().animated else max(0,min(1,(time.monotonic()-self.feedback_start)/1.8))
            p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor(mouth or "#3a3f52"));p.drawEllipse(QRectF(38,48,20,17))
            s=18*min(1,q*2);x=48+24*q;y=56+20*q
            p.setBrush(QColor("#fff0b7"));p.drawRoundedRect(QRectF(x-s/2,y-s/2,s,s),2,2)
            p.setPen(QColor("#83e4ba"));p.drawText(QRectF(4,3,88,18),Qt.AlignmentFlag.AlignCenter,"Restored")
        elif self.state.mood=="sleeping":
            p.drawArc(QRectF(42,54,12,7),180*16,180*16)
            p.setPen(QColor("#c9e8ff"));p.drawText(QRectF(73,5,22,26),Qt.AlignmentFlag.AlignCenter,"Zz")
        elif self.state.mood=="reading":
            p.drawArc(QRectF(39,47,18,12),180*16,180*16)
            p.setPen(QPen(QColor("#4c679c"),1));p.setBrush(QColor("#fff5d2"))
            p.drawRoundedRect(QRectF(29,64,38,18),3,3);p.drawLine(48,65,48,81)
        elif self.state.mood=="surprised":
            p.setBrush(QColor(mouth or "#3a3f52"));p.drawEllipse(QRectF(43,51,10,10))
            p.setPen(QPen(QColor("#ffcf76"),2));p.drawLine(83,12,83,20);p.drawPoint(83,24)
        elif drawn:
            p.drawArc(QRectF(39,47,18,12),180*16,180*16)
        if mode=="grab":
            p.setPen(QPen(QColor("#ffffff"),2));p.setBrush(QColor("#80eddd"))
            from PyQt6.QtCore import QPointF
            from PyQt6.QtGui import QPolygonF
            p.drawPolygon(QPolygonF([QPointF(72,54),QPointF(72,76),QPointF(78,69),QPointF(84,77),QPointF(88,74),QPointF(82,66),QPointF(91,66)]))
        p.restore()
        p.end()
    def show_feedback(self,mood,message):
        self.signature_start=None
        self.play.reset()
        self.rest.wake();self.manual_sleep=False
        self.state.set_mood(mood)
        self.feedback_start=time.monotonic()
        self.feedback_until=self.feedback_start+(DURATION if mood=="eating" else 1.8)
        self.feedback_message=message
        self.setToolTip(message)
        self.update()
    def on_restored(self,path):
        self.show_feedback("restoring","Restored: "+Path(path).name)
    def feed_virtual(self):
        if self.feedback_until or not self.nutrition.feed():return False
        self.show_feedback("eating","Yum! A virtual snack")
        return True
    def perform_file_action(self,action,path):
        if action not in ("read","trash"):return False
        previous=self.state.paused
        self.state.paused=True
        try:
            window=ReaderWindow() if action=="read" else TrashWindow()
            if action=="trash":window.restored.connect(self.on_restored)
            window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self.child_windows.append(window)
            window.destroyed.connect(lambda _=None,w=window:self.child_windows.remove(w) if w in self.child_windows else None)
            window.show()
            result=window.open_path(path) if action=="read" else window.feed(path)
            if result:
                self.show_feedback("reading" if action=="read" else "eating",
                    ("Read locally: " if action=="read" else "Moved to reversible trash: ")+Path(path).name)
            return bool(result)
        finally:
            self.state.paused=previous
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile(): event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)!=1 or not urls[0].isLocalFile():return
        path=urls[0].toLocalFile()
        try: preview=mascot_drop.receive({"kind":mascot_drop.FILE,"path":path})
        except ValueError as exc: self.show_feedback("surprised",str(exc));return
        previous=self.state.paused
        self.state.paused=True
        dialog=QMessageBox(self)
        dialog.setWindowTitle("Abshdy — File action")
        dialog.setText("What should Abshdy do with this file?")
        dialog.setInformativeText(preview["reason"])
        read=dialog.addButton("Read locally",QMessageBox.ButtonRole.ActionRole)
        trash=dialog.addButton("Move to reversible trash",QMessageBox.ButtonRole.ActionRole)
        dialog.addButton(QMessageBox.StandardButton.Cancel)
        dialog.exec()
        choice=dialog.clickedButton()
        try:
            if choice==read:self.handle_dropped_file(path,"read")
            elif choice==trash:self.handle_dropped_file(path,"trash")
            else:self.show_feedback(DROP_MOODS[mascot_drop.MOOD_REFUSED],preview["reason"])
        finally:
            self.state.paused=previous
        event.acceptProposedAction()
    def handle_dropped_file(self,path,choice):
        """The owner's answer, decided by the drop policy and never by the widget."""
        item={"kind":mascot_drop.FILE,"path":path}
        try:
            if choice=="read":
                grant=drop_consent.answer("read",path,True,int(time.time()))
                answer=mascot_drop.receive(item,grant)
                if answer.get("action")!="preview_and_read":
                    self._drop_feedback(answer);return False
                done=self.perform_file_action("read",path)
                self._drop_feedback(answer);return bool(done)
            if choice=="trash":
                grant=drop_consent.answer("delete",path,True,int(time.time()))
                answer=mascot_drop.confirm_delete(path,grant)
                if not answer.get("deleted"):
                    self._drop_feedback(answer);return False
                done=self.perform_file_action("trash",path)
                self._drop_feedback(answer);return bool(done)
        except (OSError,RuntimeError,ValueError) as exc:
            self.show_feedback("surprised",str(exc));return False
        self.show_feedback(DROP_MOODS[mascot_drop.MOOD_REFUSED],mascot_drop.PREVIEW_ONLY)
        return False
    def _drop_feedback(self,answer):
        """Say what the policy said, in the widget's own mood."""
        mood=DROP_MOODS.get(answer.get("mood"),"surprised") if isinstance(answer,dict) else "surprised"
        self.show_feedback(mood,answer.get("reason","") if isinstance(answer,dict) else "")
    def open_files(self,launcher=None):
        try:
            program,args=file_manager_plan(load()['file_manager'])
            ok,_=(launcher or QProcess.startDetached)(program,list(args))
            self.setToolTip("Opened "+program if ok else "Selected file manager unavailable")
            return bool(ok)
        except (OSError,RuntimeError,ValueError) as exc:
            self.setToolTip(str(exc));return False
    def perch_on_window(self,g):
        """Sit on the title bar of the window the companion is standing on.

        The window list comes from the island, which polls KWin on its own
        timer; asking on every frame would be far too expensive.
        """
        if self.island is None or self.state.paused or self.feedback_until:
            return False
        if self.play.mode!="idle":
            return False
        windows=getattr(self.island,"last_windows",None)
        if not windows:
            return False
        spot=island_windows.perch(windows,(self.x(),self.y(),self.width(),self.height()))
        if spot is None:
            return False
        self.state.x=float(max(0,spot[0]-g.x()));self.state.y=float(max(0,spot[1]-g.y()))
        self.move(spot[0],spot[1])
        return True

    def open_home(self,expand=True):
        """The island is the companion's home; the old window is only a fallback."""
        if self.island is None:
            self.island=Island(mascot=self)
            self.island.show()
            self.island.place()
        self.home=self.island
        if expand:
            self.island.recall()
            self.island.refresh_home()
        return self.island
    def open_standalone_home(self):
        """The full home window, kept for anyone who wants the bigger room."""
        if self.standalone_home is None:self.standalone_home=MascotHome(self)
        self.standalone_home.show();self.standalone_home.place();self.standalone_home.recall()
        return self.standalone_home
    def closeEvent(self,event):
        self.toggle_auto_media(False)
        if self.media_process.state()!=QProcess.ProcessState.NotRunning:self.media_process.waitForFinished(500)
        if self.island is not None:self.island.close()
        if self.standalone_home is not None:self.standalone_home.close()
        super().closeEvent(event)
    def contextMenuEvent(self,event):
        menu=QMenu(self)
        pause=menu.addAction("Resume movement" if self.state.paused else "Pause movement")
        reduced=menu.addAction("Reduced motion"); reduced.setCheckable(True); reduced.setChecked(self.state.reduced_motion)
        react=menu.addAction("React to cursor");react.setCheckable(True);react.setChecked(self.cursor_reactions)
        nap=menu.addAction("Wake up" if self.rest.sleeping else "Take a nap")
        auto=menu.addAction("Sleep when cursor is idle");auto.setCheckable(True);auto.setChecked(self.auto_sleep)
        modes=menu.addMenu("Activity mode");mode_actions={}
        for key,label in (("normal","Normal"),("gaming","Gaming"),("private","Incognito"),("video","Movie"),("music","Music")):
            act=modes.addAction(label);act.setCheckable(True);act.setChecked(key==("private" if self.activity.private else "gaming" if self.activity.gaming else "video" if self.activity.video else "music" if self.activity.music else "normal"));mode_actions[act]=key
        auto_media=menu.addAction("Auto media reaction (treat playback as music)");auto_media.setCheckable(True);auto_media.setChecked(self.auto_media)
        signature=menu.addAction(PROFILES[self.selection.species].name)
        files=menu.addAction("Open files")
        home=menu.addAction("Open mascot home")
        close=menu.addAction("Hide mascot")
        selected=menu.exec(event.globalPos())
        if selected==pause: self.state.paused=not self.state.paused
        elif selected==reduced:
            self.state.reduced_motion=reduced.isChecked()
            prefs=load();prefs['reduced_motion']=self.state.reduced_motion;save(prefs)
        elif selected==react:
            self.cursor_reactions=react.isChecked()
            prefs=load();prefs["cursor_reactions"]=self.cursor_reactions;save(prefs)
            if not self.cursor_reactions:self.proximity.reset()
        elif selected==nap:self.toggle_sleep()
        elif selected==auto:
            self.auto_sleep=auto.isChecked();prefs=load();prefs["auto_sleep"]=self.auto_sleep;save(prefs)
        elif selected==auto_media:self.toggle_auto_media(auto_media.isChecked())
        elif selected in mode_actions:self.select_activity(mode_actions[selected])
        elif selected==signature:self.start_signature()
        elif selected==files:self.open_files()
        elif selected==home:self.open_home()
        elif selected==close: self.close()
def open_home_at_start(mascot):
    """The companion's island is open, collapsed, as soon as the machine starts."""
    return mascot.open_home(expand=False)


def main():
    app=QApplication(sys.argv)
    if not load()['mascot_enabled']:return 0
    mascot=Mascot(); mascot.show(); open_home_at_start(mascot); return app.exec()
if __name__=="__main__":
    sys.exit(main())
