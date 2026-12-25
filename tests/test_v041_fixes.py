import sys
import pytest
from app.engine.layouts import needs_shift, shift_instruction
from app.engine.plan import build_plan
from app.engine.session import TypingSession

LESSONS=[{"id":"l1","title":"Home row: left hand","level":1},
{"id":"l2","title":"Home row: right hand","level":1}]

def test_completed_lesson_never_repeats_in_plan():
    for statuses in ({"l1":"completed"},{"l1":"mastered"}):
        plan=build_plan(lessons=LESSONS,statuses=statuses,session_count=5,avg_accuracy=93)
        lesson=[i for i in plan.items if i.kind=="lesson"][0]
        assert lesson.lesson_id=="l2"
    plan=build_plan(lessons=LESSONS,statuses={"l1":"completed","l2":"completed"},session_count=5,avg_accuracy=93)
    assert [i for i in plan.items if i.kind=="lesson"][0].lesson_id is None

def test_shift_instruction_opposite_hand():
    assert needs_shift("A") and not needs_shift("a")
    assert shift_instruction("A")=="hold Right Shift + Left pinky"
    assert shift_instruction("P")=="hold Left Shift + Right pinky"
    assert shift_instruction("!")=="hold Right Shift + Left pinky"

@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)

def test_wrap_space_not_zero_width_at_next_line_start(qapp):
    from PySide6.QtGui import QFontMetrics
    from app.ui.widgets.typing_view import TypingView
    view=TypingView(); view.resize(420,220)
    text=" ".join(["glass"]*30)
    view.set_session(TypingSession(text)); view.show(); qapp.processEvents()
    lines=view._ensure_layout(QFontMetrics(view._font()))
    for line in lines:
        assert not (line and line[0][1]==" " and line[0][3]==0)
        for _i,ch,x,w in line:
            if ch==" ": assert w>0
    # first char of a wrapped line has no overlapping space entry
    for line in lines[1:]:
        assert line[0][1]!=" "

def test_wrong_case_clear_feedback_and_shift_hint(qapp):
    from app.ui.sound import SoundPlayer
    from app.ui.widgets.session_runner import SessionRunner
    r=SessionRunner(SoundPlayer()); r.resize(900,600); r.show()
    r.start("A cat")
    qapp.processEvents()
    assert "Right Shift" in r._finger.text()
    r.view._feed("a")
    qapp.processEvents()
    assert r.session.error_units==1
    assert "Wrong case" in r._finger.text()
    assert "Right Shift" in r._finger.text()

def test_weak_drill_next_and_dashboard_button(qapp,db):
    from app.data.repositories import ProfileRepository,SettingsRepository
    from app.ui.context import PageContext
    from app.ui.pages.dashboard import DashboardPage
    from app.ui.pages.learn import LearnPage
    from app.ui.sound import SoundPlayer
    from app.ui.theme import palette_for
    from app.data.repositories import StatsRepository
    from app.engine.plan import PlanItem
    profile=ProfileRepository(db).create("Next")
    ctx=PageContext(db=db,sound=SoundPlayer(),profile_id=lambda:profile.id,
        settings=SettingsRepository(db),palette=lambda:palette_for("dark"))
    page=LearnPage(ctx); page.resize(1100,760); page.refresh(); page.show()
    page._start_plan_item(PlanItem(kind="weak_drill",title="Weak-key drill: s",reason="",minutes=5,weak_units=("s",)))
    text="".join(page.runner.session.target)
    for ch in text: page.runner.session.feed(ch)
    page.runner._complete(completed=True); qapp.processEvents()
    assert page.runner._continue_btn.isVisible()
    assert page.runner._continue_btn.text().startswith("Next:")
    # Dashboard start-next button exists and fires callback
    fired=[]
    dash=DashboardPage(StatsRepository(db),ctx=ctx,on_open_plan=lambda:None,
        on_start_next=lambda:fired.append(1))
    dash.set_profile(profile.id,"Next"); dash.show(); qapp.processEvents()
    assert dash._start_next_btn.isVisible()
    dash._start_next_btn.click(); assert fired==[1]

def test_dashboard_shrinks_at_minimum_window(qapp,db):
    """Windows CI: wide Segoe metrics forced dashboard past page width."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel,QScrollArea,QSizePolicy
    from app.data.repositories import ProfileRepository,StatsRepository
    from app.ui.pages.dashboard import DashboardPage
    profile=ProfileRepository(db).create("Narrow")
    dash=DashboardPage(StatsRepository(db),on_open_plan=lambda:None,
        on_start_next=lambda:None,on_open_schedule=lambda:None)
    dash.set_profile(profile.id,"Narrow")
    dash.resize(678,600); dash.show(); qapp.processEvents()
    scroll=dash.findChild(QScrollArea)
    assert scroll.horizontalScrollBarPolicy()==Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    for btn in (dash._start_next_btn,dash._open_plan_btn,dash._open_schedule_btn):
        assert btn.minimumWidth()==0
        assert btn.sizePolicy().horizontalPolicy()==QSizePolicy.Policy.Ignored
    for label in dash.findChildren(QLabel):
        if label.isVisible() and label.width()>0:
            right=label.mapTo(dash,label.rect().topRight()).x()
            assert right<=dash.width()+2,(label.text()[:40],right,dash.width())
