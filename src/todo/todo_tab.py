#!/usr/bin/python3
# -*- coding: UTF-8 -*-
from __future__ import annotations

import datetime
import tkinter as tk
import xml.etree.ElementTree as et
from typing import Unpack, cast, override

from pygui_simple.tkwin.framectrl import FrameCtrl
from pygui_simple.winbasic import WinBasic, on_message
from pyutilities_simple.logit import pv

from src.action_sys import ActTyp
from src.database.time_database import TimeDatabase
from src.database.time_database_type import (
    PlanDataDict,
    Reminder,
    ReminderDataDict,
    StatusEnum,
)
from src.schedule import Schedule
from src.todo.dialog_edit import EditTodoDialog
from src.todo.page_base import BaseTodoPage
from src.todo.page_today import TodayTodoPage
from src.todo.todo_type import (
    Todo,
    TodoData,
    TodoDataAttr,
    TodoOptionalData,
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
        self._todos: dict[int, TodoData] = {}
        self._eids: list[int] = []

        self._active_page_name: str | None = None

        self._pages: dict[str, BaseTodoPage] = {}

        tudu_tab = self._app.get_control("tabTodo")
        self._pages["TodayTodo"] = TodayTodoPage(tudu_tab, self, "Today")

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

    def _plandata2tododata(self, plan_data: PlanDataDict):
        tudu_data: TodoData = {
            "name": plan_data["name"],
            "note": plan_data["note"],
            "tags": plan_data["tags"],
            "fid": plan_data["fid"],
            "status": plan_data["status"],
            "reminder": None,
            "next_reminder_dtime": None,
        }

        return tudu_data

    def open_todos(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ = self._open(db_path)

        plans = self._todos_db.read_plans()
        for tid, plan_data in plans.items():
            eids = list(plan_data["reminders"].keys())
            if len(eids) > 0:
                eid = eids[0]
                reminder_data = plan_data["reminders"][eid]
                if clock_time := reminder_data["clk_time"]:
                    self._schedule.add_event(eid, plan_data["name"], clock_time, reminder_data["every"],
                        reminder_data["unit"], reminder_data["custom"],
                        reminder_data["cycbgn_dtime"], reminder_data["cycend_dtime"],
                        ActTyp.DRIPPING_WATER)

                reminder: Reminder | None = {
                    "eid": eid,
                    "data": reminder_data
                }
            else:
                reminder = None

            tudu_data = self._plandata2tododata(plan_data)
            tudu_data["reminder"] = reminder

            self._todos[tid] = tudu_data

        _ = self.on_show_todaypage()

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
        tudus: dict[int, TodoData] = {}
        now = datetime.datetime.now()
        today = now.date()
        for tid, tudu_data in self._todos.items():
            if tudu_data["status"] != StatusEnum.COMPLETED:
                if reminder := tudu_data["reminder"]:
                    eid = reminder["eid"]
                    if eid:
                        next_reminder_dtime = self._schedule.next_reminder(eid)
                        tudu_data["next_reminder_dtime"] = next_reminder_dtime
                        if next_reminder_dtime and next_reminder_dtime.date() == today:
                            tudus[tid] = tudu_data
                    else:
                        tudus[tid] = tudu_data
                else:
                    tudus[tid] = tudu_data

        self._show_page("TodayTodo", todos=tudus)

        return True

    @on_message("OpenEditTodoDlg")
    def on_show_editdlg(self, **kwargs: object):
        x, y = cast(tuple[int, int], kwargs['mousepos'])
        edit_todo_dlg = EditTodoDialog(self, self._edit_todo_dlg_cfg, self)
        edit_todo_dlg.do_show(self, (x, y), **kwargs)

        return True

    @on_message("NewTodo")
    def on_new_todo(self, **kwargs: object):
        plan_data = cast(PlanDataDict, kwargs["plandata"])
        # reminder_data: ReminderDataDict = cast(ReminderDataDict, kwargs["reminderdata"])
        tid = self._todos_db.add_plan(**plan_data)
        # _ = self._todos_db.add_reminder(tid, 0, **reminder_data)
        tudu = cast(TodoData, kwargs['tododata'])
        self._todos[tid] = tudu

        return tid

    @on_message("GetTodo")
    def on_get_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        plan_data= self._todos_db.get_plandata(tid)
        tudu_data = self._plandata2tododata(plan_data) 
        eids = list(plan_data["reminders"].keys())
        if len(eids) > 0:
            eid = eids[0]
            reminder_data = plan_data["reminders"][eid]
            reminder: Reminder = {
                    "eid": eid,
                    "data": reminder_data
                }
            tudu_data["reminder"] = reminder
        tudu: Todo = {
            "tid": tid,
            "data": tudu_data
        }
        return tudu

    @on_message("AddTodoReminder")
    def on_add_reminder(self, tid: int, eid: int, reminder_data: ReminderDataDict):
        _ = self._todos_db.add_reminder(tid, eid, **reminder_data)

        tudu_data = self._todos[tid]
        tudu_data["reminder"] = {
            "eid": eid,
            "data": reminder_data
        }

        clock_time = reminder_data["clk_time"]
        assert clock_time is not None
        cycbgn_dtime = reminder_data["cycbgn_dtime"]
        assert cycbgn_dtime is not None

        self._schedule.add_event(eid, tudu_data["name"], clock_time, reminder_data["every"],
        reminder_data["unit"], reminder_data["custom"],
        cycbgn_dtime, reminder_data["cycend_dtime"],
        ActTyp.DRIPPING_WATER)

        return True

    @on_message("ModifyTodoReminder")
    def on_modify_reminder(self, tid: int, eid: int, reminder_data: ReminderDataDict):
        _ = self._todos_db.modify_reminder(tid, eid, **reminder_data)

        tudu_data = self._todos[tid]
        assert tudu_data["reminder"] is not None
        tudu_data["reminder"]["data"] = reminder_data

        clock_time = reminder_data["clk_time"]
        assert clock_time is not None
        cycbgn_dtime = reminder_data["cycbgn_dtime"]
        assert cycbgn_dtime is not None
        _ = self._schedule.modify_event(eid, clock_time, cycbgn_dtime, tudu_data["name"], 
            reminder_data["every"], reminder_data["unit"], reminder_data["custom"],
            reminder_data["cycend_dtime"])

        return True

    @on_message("DelTodoReminder")
    def on_del_reminder(self, tid: int, eid: int):
        _ = self._todos_db.del_reminder(tid, eid)

        self._todos[tid]["reminder"] = None

        _ = self._schedule.del_event(eid)

        return True

    @on_message("ModifyTodo")
    def on_modify_todo(self, tid: int, **kwargs: Unpack[TodoOptionalData]):
        # tid = cast(int, kwargs["tid"])

        for attr in TodoDataAttr:
            if attr in kwargs:
                new_val = \
                    cast(str | list[str] | int | Reminder | datetime.datetime | None, kwargs[attr])
                match attr:
                    case "name":
                        new_name = cast(str, new_val)
                        _ = self._todos_db.modify_plan(tid, name=new_name)
                    case "note":
                        new_note = cast(str, new_val)
                        _ = self._todos_db.modify_plan(tid, note=new_note)
                    case "tags":
                        new_tags= cast(list[str], new_val)
                        _ = self._todos_db.modify_plan(tid, tags=new_tags)
                    case "fid":
                        new_fid = cast(int, new_val)
                        _ = self._todos_db.modify_plan(tid, fid=new_fid)
                    case "status":
                        new_status = cast(StatusEnum, new_val)
                        _ = self._todos_db.modify_plan(tid, status=new_status)
                    case "reminder":
                        pass
                    case _:
                        raise KeyError(f"There is no {attr} in #{tid} todo {self._todos[tid]['name']}")

        return True

    @on_message("RecordTodo")
    def on_record_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        strt_dtime = cast(datetime.datetime, kwargs["strt_dtime"])
        status = cast(StatusEnum, kwargs["status"])

        name = self._todos[tid]["name"]
        _ = self._todos_db.add_record(pid=tid, name=name, bgn_dtime=strt_dtime, duration=0)
        _ = self._todos_db.modify_plan(tid, status=status)

        return True

    @on_message("DeleteTodo")
    def on_delete_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        del self._todos[tid]
        self._todos_db.del_plan(tid)

        return True

    @on_message("GetNextReminderDtime")
    def _on_get_next_remider_dtime(self, **kwargs: object):
        eid = cast(int, kwargs["eid"])
        from_dtime = cast(datetime.datetime | None, kwargs["from_dtime"])

        return self._schedule.next_reminder(eid, from_dtime)

    def tick(self):
        if self._active_page_name:
            page = self._pages[self._active_page_name]
            page.tick()

    @override
    def destroy(self, **kwargs: object):
        """ _summary_
        """
        for page in self._pages.values():
            page.destroy(**kwargs)
        self._pages.clear()
        super().destroy(**kwargs)
