import datetime
import xml.etree.ElementTree as et
from copy import deepcopy
from typing import cast, override

from pygui_simple.tkwin.dialogctrl import tkDialogCtrl
from pygui_simple.tkwin.tkcontrols import (
    CalendarCtrl,
    EntryCtrl,
    LabelCtrl,
    SlideSwitchCtrl,
    TimeScrollPickerCtrl,
)
from pygui_simple.winbasic import Widget, WinBasic, on_message
from pyutilities_simple.logit import po, pv  # pyright: ignore[reportUnusedImport]  # noqa: F401

from src.database.time_database_type import (
    TimeUnit,
    date2str,
    default_reminder_data,
    str2date,
    str2time,
    time2str,
)
from src.todo.dialog_repeat_cycle import RepeatCycleDlg
from src.todo.todo_type import Todo


class EditTodoDialog(tkDialogCtrl):
    """_summary_

    Attributes:
        _variable_ (_type_): _description_
    """
    def __init__(self, parent: Widget, dlg_cfg: et.Element, owner: WinBasic):
        """_summary_

        Args:
            owner (tkWin): _description_
            dlg_cfg (et.Element): _description_
        """
        self._todo: Todo | None = None
        self._todo_old: Todo | None = None
        super().__init__(parent, dlg_cfg, owner)

        self._repeatcycledlg_cfg: et.Element = owner.read_customctrlcfg("resources\\RepeatCycleDlg.xml")

    @property
    def todo(self):
        assert self._todo is not None
        return self._todo

    @override
    def _beforego(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        self._todo = cast(Todo, self.owner.process_message("GetTodo", tid=tid))
        self._todo_old = deepcopy(self._todo)

        tudu_data = self._todo["data"]
        entry_name = cast(EntryCtrl, self.get_control("txtNameEditTodo"))
        entry_name.set_text(tudu_data["name"])
        entry_note = cast(EntryCtrl, self.get_control("txtNoteEditTodo"))
        entry_note.set_text(tudu_data["note"])

        if next_reminder_dtime := tudu_data["next_reminder_dtime"]:
            lbl_date = cast(LabelCtrl, self.get_control("lblSelDateEditTodo"))
            lbl_date.set_text(date2str(next_reminder_dtime.date()))
            sls_date = cast(SlideSwitchCtrl, self.get_control("slsDateEditTodo"))
            sls_date.set_state(True, False)

            lbl_time = cast(LabelCtrl, self.get_control("lblSelTimeEditTodo"))
            lbl_time.set_text(time2str(next_reminder_dtime.time()))
            sls_time = cast(SlideSwitchCtrl, self.get_control("slsTimeEditTodo"))
            sls_time.set_state(True, False)

        calendar = cast(CalendarCtrl, self.get_control("cadDateEditTodo"))
        calendar.cancel_select()
        calendar.hide()
        time_scrollerpicker_ctrl = cast(TimeScrollPickerCtrl, self.get_control("tspTimeEditTodo"))
        time_scrollerpicker_ctrl.hide()

        # frm = cast(FrameCtrl, self.get_control(idctrl="frmEndEditTodo"))
        # frm.hide()

        date_slideswitch = cast(SlideSwitchCtrl, self.get_control("slsDateEditTodo"))
        date_slideswitch.watch_event("Switch", "SwitchDate")

        time_slideswitch = cast(SlideSwitchCtrl, self.get_control("slsTimeEditTodo"))
        time_slideswitch.watch_event("Switch", "SwitchTime")

    @override
    def _confirm(self, **kwargs: object):
        assert self._todo_old is not None

        tudu_data = self.todo["data"]
        entry_name = cast(EntryCtrl, self.get_control("txtNameEditTodo"))
        tudu_data["name"] = entry_name.get_text()
        entry_note = cast(EntryCtrl, self.get_control("txtNoteEditTodo"))
        tudu_data["note"] = entry_note.get_text()

        lbl_date = cast(LabelCtrl, self.get_control("lblSelDateEditTodo"))
        date_str = lbl_date.get_text()
        new_date = str2date(date_str)

        lbl_time = cast(LabelCtrl, self.get_control("lblSelTimeEditTodo"))
        time_str = lbl_time.get_text()
        new_time = str2time(time_str)

        reminder = self.todo["data"]["reminder"]
        if reminder:
            reminder_data = reminder["data"]
        else:
            reminder_data = default_reminder_data()
            self.todo["data"]["reminder"] = {
                "eid": 0,
                "data": reminder_data
            }

        if new_date and new_time:
            reminder_data['clk_time'] = new_time
            reminder_data["cycbgn_dtime"] = datetime.datetime.combine(new_date, new_time)
        elif new_date:
            reminder_data['clk_time'] = None
            reminder_data["cycbgn_dtime"] = datetime.datetime.combine(new_date, datetime.time(0, 0, 0))
        elif (not new_date) and (not new_time):
            reminder_data = default_reminder_data()
        else:
            raise RuntimeError(f"error date: {new_date}, time: {new_time}")

        # pv(self._todo_dict["reminder"])

        # TODO: compare self._todo_dict with self._todo_old


        _ = self.owner.process_message("ModifyTodo", todo=self._todo)

        self.destroy(confirm=True, **kwargs)

    @on_message("lblSelDateEditTodo")
    def on_switch_select_date(self, **_: object):
        lbl_date = cast(LabelCtrl, self.get_control("lblSelDateEditTodo"))
        calendar = cast(CalendarCtrl, self.get_control("cadDateEditTodo"))
        if lbl_date.get_text():
            calendar.hide(calendar.visible)
            # slideswitch = cast(SlideSwitchCtrl, self.get_control("slsDateEditTodo"))
            # slideswitch.set_state(calendar.visible)

        return True

    @on_message("SwitchDate")
    def on_switch_date(self, **kwargs: object):
        val = cast(bool, kwargs['val'])
        calendar = cast(CalendarCtrl, self.get_control("cadDateEditTodo"))
        if not val:
            calendar.cancel_select()
            lbl = cast(LabelCtrl, self.get_control("lblSelDateEditTodo"))
            lbl.set_text("")
        calendar.hide(not val)

        return True

    @on_message("cadDateEditTodo")
    def on_select_date(self, **kwargs: object):
        new_date = cast(datetime.date, kwargs['val'])

        date_text = date2str(new_date)
        lbl_date = cast(LabelCtrl, self.get_control("lblSelDateEditTodo"))
        lbl_date.set_text(date_text)

        return True

    @on_message("lblSelTimeEditTodo")
    def on_switch_select_time(self, **_: object):
        lbl_time = cast(LabelCtrl, self.get_control("lblSelTimeEditTodo"))
        time_scrollerpicker_ctrl = cast(TimeScrollPickerCtrl, self.get_control("tspTimeEditTodo"))
        if lbl_time.get_text():
            time_scrollerpicker_ctrl.hide(time_scrollerpicker_ctrl.visible)
            # slideswitch = cast(SlideSwitchCtrl, self.get_control("slsDateEditTodo"))
            # slideswitch.set_state(calendar.visible)

        return True

    @on_message("SwitchTime")
    def on_switch_time(self, **kwargs: object):
        val = cast(bool, kwargs['val'])
        time_scrollerpicker_ctrl = cast(TimeScrollPickerCtrl, self.get_control("tspTimeEditTodo"))
        if not val:
            lbl_time = cast(LabelCtrl, self.get_control("lblSelTimeEditTodo"))
            lbl_time.set_text("")
        time_scrollerpicker_ctrl.hide(not val)

        return True

    @on_message("tspTimeEditTodo")
    def on_select_time(self, **kwargs: object):
        new_time = cast(datetime.time, kwargs['val'])

        time_text = time2str(new_time)
        lbl_time = cast(LabelCtrl, self.get_control("lblSelTimeEditTodo"))
        lbl_time.set_text(time_text)

        return True

    @on_message("lblSelCycleEditTodo")
    def on_select_cycle(self, **kwargs: object):
        lbl = cast(LabelCtrl, self.get_control(idctrl="lblSelCycleEditTodo"))
        cycle_info = lbl.get_text()
        x, y = cast(tuple[int, int], kwargs["mousepos"])
        # dlg_id = "dlgRepeatCycle"
        # dlg_cfg = self._app.get_customctrlcfg(dlg_id)
        dlg = RepeatCycleDlg(self, self._repeatcycledlg_cfg, self)
        dlg.do_show(self, (x+20, y+20), cycle_info=cycle_info)

        return True

    @on_message("ModifyCycle")
    def on_modify_cycle(self, **kwargs: object):
        assert self._todo is not None
        cycle_info = cast(str, kwargs["cycle_info"])
        lbl = cast(LabelCtrl, self.get_control(idctrl="lblSelCycleEditTodo"))
        lbl.set_text(cycle_info)

        reminder = self._todo["data"]["reminder"]
        assert reminder is not None
        reminder_data= reminder["data"]
        reminder_data["every"] = cast(int, kwargs["every"])
        reminder_data["unit"] = cast(TimeUnit, kwargs["frq"])

        return True
