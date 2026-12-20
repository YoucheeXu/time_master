#!/usr/bin/python3
# -*- coding: UTF-8 -*-
from __future__ import annotations

import datetime
import tkinter as tk
import xml.etree.ElementTree as et
from typing import cast, override

from pygui_simple.tkwin.framectrl import FrameCtrl
from pygui_simple.winbasic import WinBasic, on_message

from src.action_sys import ActTyp
from src.database.time_database import TimeDatabase
from src.database.time_database_type import (
    PlanDataDict,
    ReminderDataDict,
    StatusEnum,
)
from src.pagectrl import PageCtrl
from src.schedule import Schedule
from src.todo.dialog_edit import EditTodoDialog
from src.todo.page_today import TodayTodoPage
from src.todo.todo_type import (
    ReminderInfo,
    Todo,
    TodoData,
    TodosDict,
)


class TodoTab(WinBasic):
    """ _summary_

    Attributes:
        _app (_type_): _description_
        _schedule (_type_): _description_
        _todo_db (_type_): _description_
    """
    def __init__(self, owner: WinBasic, schedule: Schedule) -> None:
        """_summary_

        Args:
            owner (_type_): _description_
            schedule (_type_): _description_
        """
        super().__init__(owner.path)

        self._app: WinBasic = owner
        self._app.filter_message(self.process_message)
        self._schedule: Schedule = schedule

        self._todos_db: TimeDatabase = TimeDatabase()
        self._todos: TodosDict = {}
        self._eids: list[int] = []

        self._active_page_name: str | None = None

        self._pages: dict[str, PageCtrl] = {}
        # self._pages_frame: dict[str, tk.Frame] = {}

        tudu_tab = self._app.get_control("tabTodo")
        self._pages["TodayTodo"] = TodayTodoPage(tudu_tab, self._app, "Today")

        parent = cast(FrameCtrl, self._app.get_control("tabTodo")).control
        for page in self._pages.values():
            # page.frame.grid(row=0, column=0, sticky="nsew")
            page.assemble({"layout": "grid",
                        "grid": "{'row':0, 'column':0, 'sticky':'nsew'}"})
        _ = parent.grid_rowconfigure(0, weight=1)
        _ = parent.grid_columnconfigure(0, weight=1)

        self._main_pages_frame: tk.Frame = cast(FrameCtrl, self._app.get_control("frmMainTodo")).control

        frm_today = self._app.get_control("frmTodayTodo")
        frm_today.watch_event("<Button-1>")

        self._edit_todo_dlg_cfg: et.Element = self._app.read_customctrlcfg("resources\\EditTodoDlg.xml")

    def _open(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ =  self._todos_db.open(db_path)

    def new_todos(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ = self._open(db_path)

    def open_todos(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ = self._open(db_path)

        plans = self._todos_db.read_plans()
        for tid, plandata in plans.items():
            eids = list(plandata["reminders"].keys())
            if len(eids) > 0:
                eid = eids[0]
                reminder_data = plandata["reminders"][eid]
                if clock_time := reminder_data["clk_time"]:
                    self._schedule.add_event(eid, plandata["name"], clock_time, reminder_data["every"],
                        reminder_data["unit"], reminder_data["custom"],
                        reminder_data["cycbgn_dtime"], reminder_data["cycend_dtime"],
                        ActTyp.DRIPPING_WATER)
                tudu: TodoData = {
                    "name": plandata["name"],
                    "note": plandata["note"],
                    "tags": plandata["tags"],
                    "fid": plandata["fid"],
                    "status": plandata["status"],
                    "reminder_id": eid,
                    "reminder": reminder_data,
                    "reminder_infos": []
                }
                self._todos[tid] = tudu

        _ = self.on_show_todaypage()

    def _get_todos_by_day(self, day: datetime.date):
        tudus: TodosDict = {}

        for tid, todo in self._todos.items():
            eid = todo["reminder_id"] 
            if eid == 0:
                reminderdata = todo["reminder"]
                # assert reminderdata is not None
                cycbgn_dtime = reminderdata["cycbgn_dtime"]
                assert cycbgn_dtime is not None
                if cycbgn_dtime.date() == day:
                    tudus[tid] = todo
            else:
                day_agenda = self._schedule.agendas_on_date(day)
                if eid in day_agenda:
                    tudus[tid] = todo
                    agendas = day_agenda[eid]
                    for agenda in agendas:
                        reminder_info: ReminderInfo = {
                            "clock_time": agenda.clock,
                            "completed": False
                        }
                        tudus[tid]["reminder_infos"].append(reminder_info)

        return tudus

    def open_todo_detail_dlg(self, x: int, y: int, **kwargs: object) -> None:
        # dlg_id = "dlgEditTodo"
        # dlg_cfg = self._app.get_customctrlcfg(dlg_id)
        edit_todo_dlg = EditTodoDialog(self, self._edit_todo_dlg_cfg, self)
        edit_todo_dlg.do_show(self, (x, y), **kwargs)

    def _show_page(self, page_name: str, **kwargs: object):
        for name, page in self._pages.items():
            if name == page_name:
                self._active_page_name = name
                page.show(**kwargs)
            else:
                page.hide()

    @on_message("ShowPage")
    def on_show_page(self, **kwargs: object):
        page_name = cast(str, kwargs["page"])
        self._show_page(page_name)

        return True

    @on_message("ShowMainPage")
    def on_show_mainpage(self, **_: object):
        self._main_pages_frame.tkraise()
        self._active_page_name = None

        return True

    @on_message("lblTitleToday", "lblNumberToday", "frmTodayTodo")
    def on_show_todaypage(self, **_: object):
        tudus: TodosDict = {}
        now = datetime.datetime.now()
        day = now.date()
        for tid, todo_data in self._todos.items():
            eid = todo_data["reminder_id"]
            if eid == 0:
                cycbgn_dtime = todo_data["reminder"]["cycbgn_dtime"]
                cycend_dtime = todo_data["reminder"]["cycend_dtime"]
                assert cycbgn_dtime is not None
                if todo_data["status"] == StatusEnum.ONGOING and cycbgn_dtime <= now:
                    if cycend_dtime is None or cycend_dtime >= now:
                        tudus[tid] = todo_data
            else:
                day_agenda = self._schedule.agendas_on_date(day)
                if eid in day_agenda:
                    tudus[tid] = todo_data
                    agendas = day_agenda[eid]
                    for agenda in agendas:
                        reminderinfo: ReminderInfo = {
                            "clock_time": agenda.clock,
                            "completed": False
                        }
                        tudus[tid]["reminder_infos"].append(reminderinfo)

        self._show_page("TodayTodo", todos=tudus)

        return True

    @on_message("OpenEditTodoDlg")
    def on_show_editdlg(self, **kwargs: object):
        # tudu_dict = cast(TodoDict, kwargs['todo_dict'])
        x, y = cast(tuple[int, int], kwargs['mousepos'])
        self.open_todo_detail_dlg(x, y, **kwargs)

        return True

    @on_message("NewTodo")
    def on_new_todo(self, **kwargs: object):
        plan_data = cast(PlanDataDict, kwargs["plandata"])
        reminder_data: ReminderDataDict = cast(ReminderDataDict, kwargs["reminderdata"])
        tid = self._todos_db.add_plan(**plan_data)
        _ = self._todos_db.add_reminder(tid, 0, **reminder_data)
        tudu = cast(TodoData, kwargs['tododata'])
        self._todos[tid] = tudu

        return tid

    @on_message("ModifyTodo")
    def on_modify_todo(self, **kwargs: object):
        tudu = cast(Todo, kwargs["todo"])

        tudu_data = tudu["data"]
        # plandata: PlanDataDict = {
        #     "name": tududata["name"],
        #     "note": tududata["note"],
        #     "tags": tududata["tags"],
        #     "iid": None,
        #     "fid": tududata["fid"],
        #     "reminders": {},
        #     "action": ActTyp.NOACTION,
        #     "status": tududata["status"],
        #     "location": None,
        #     "sums": 0
        # }

        tid = tudu["tid"]
        # _ = self._todos_db.modify_plan(tid, **plandata)
        if eid := tudu_data["reminder_id"]:
            reminder_data = tudu_data["reminder"]
            if self._todos[tid]["reminder_id"]:
                _ = self._todos_db.del_reminder(tid, 0)
                _ = self._todos_db.add_reminder(tid, eid, **reminder_data)
            else:
                _ = self._todos_db.modify_reminder(tid, eid, **reminder_data)
            clock_time = reminder_data["clk_time"]
            assert clock_time is not None
            cycbgn_dtime = reminder_data["cycbgn_dtime"]
            assert cycbgn_dtime is not None
            if eid in self._schedule.events:
                _ = self._schedule.modify_event(eid, clock_time, cycbgn_dtime, tudu_data["name"], 
                    reminder_data["every"], reminder_data["unit"], reminder_data["custom"], reminder_data["cycend_dtime"])
            else:
                self._schedule.add_event(eid, tudu_data["name"], clock_time, reminder_data["every"],
                reminder_data["unit"], reminder_data["custom"],
                cycbgn_dtime, reminder_data["cycend_dtime"],
                ActTyp.DRIPPING_WATER)

        self._todos[tid] = tudu["data"]

        if self._active_page_name:
            self._pages[self._active_page_name].refresh()

        return True

    @on_message("DeleteTodo")
    def on_delete_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        del self._todos[tid]
        self._todos_db.del_plan(tid)

    @override
    def destroy(self, **kwargs: object):
        """ _summary_
        """
        for page in self._pages.values():
            page.destroy(**kwargs)
        self._pages.clear()
        super().destroy(**kwargs)
