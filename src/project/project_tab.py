#!/usr/bin/python3
# -*- coding: UTF-8 -*-
from __future__ import annotations

import tkinter as tk
import xml.etree.ElementTree as et
from datetime import time
from typing import cast, override

from pygui_simple.tkwin.tkcontrol import tkControl
from pygui_simple.winbasic import Container, WinBasic, on_message

from src.action_sys import ActTyp
from src.database.time_database import TimeDatabase
from src.database.time_database_type import (
    PlanDataDict,
    ReminderDataDict,
    StatusEnum,
)
from src.pagectrl import PageCtrl
from src.project.dialog_edit import EditProjectDialog
from src.project.page_project import ProjectPage
from src.project.project_type import Project, ProjectData, default_project_data
from src.schedule import Schedule


class ProjectTab(WinBasic):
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

        self._projects_db: TimeDatabase = TimeDatabase()

        self._active_page_name: str | None = None

        self._pages: dict[str, PageCtrl] = {}

        project_tab = self._app.get_control("tabProject")
        self._pages["Projects"] = ProjectPage(project_tab, self._app, "Project")

        parent = cast(tk.Frame, cast(tkControl, self._app.get_control("tabProject")).control)
        for page in self._pages.values():
            # page.frame.grid(row=0, column=0, sticky="nsew")
            page.assemble({"layout": "grid",
                        "grid": "{'row':0, 'column':0, 'sticky':'nsew'}"})
        _ = parent.grid_rowconfigure(0, weight=1)
        _ = parent.grid_columnconfigure(0, weight=1)

        self._main_pages_frame: tk.Frame = cast(tk.Frame, cast(tkControl, self._app.get_control("frmMainProject")).control)

        self._editdlg_cfg: et.Element = self._app.read_customctrlcfg("resources\\EditTodoDlg.xml")

        # self._pages["Project"].show()

    def _open(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ =  self._projects_db.open(db_path)

    def new_projects(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ = self._open(db_path)

    def open_projects(self, db_path: str):
        """ _summary_
        Args:
            db_path (type): _description_
        """
        _ = self._open(db_path)
        projects: dict[int, ProjectData] = {}
        completed_projects: dict[int, ProjectData] = {}
        plans = self._projects_db.read_plans()
        for pid, plandata in plans.items():
            reminders = plandata["reminders"]
            if len(reminders) > 0:
                eid = next(iter(reminders.keys()))
                reminder_data = reminders[eid]
                clock_time = reminder_data["clk_time"] if reminder_data["clk_time"] else time(9, 0)
                self._schedule.add_event(eid, plandata["name"], clock_time, reminder_data["every"],
                    reminder_data["unit"], reminder_data["custom"],
                    reminder_data["cycbgn_dtime"], reminder_data["cycend_dtime"],
                    ActTyp.DRIPPING_WATER)
            if plandata["fid"] == -1:
                status = plandata["status"]
                project_data = self._plandata2projectdata(plandata)
                if status == StatusEnum.COMPLETED:
                    completed_projects[pid] = project_data
                else:
                    projects[pid] = project_data

        # mock data
        completed_project_data = default_project_data()
        completed_project_data["name"] = "Week Junior"
        completed_projects[9] = completed_project_data

        self._pages["Projects"].show(projects=projects, completed_projects=completed_projects)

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
        self._main_pages_frame.tkraise()  # pyright: ignore[reportUnknownMemberType]
        self._active_page_name = None

        return True

    @on_message("lblTitleProject", "lblNumberProject")
    def on_show_projectpage(self, **_: object):
        self._show_page("Project")

        return True

    @on_message("NewProject")
    def on_new_project(self, **kwargs: object):
        project_data = cast(ProjectData, kwargs["project_data"])
        plan_data: PlanDataDict = {
            "name": project_data["name"],
            "note": project_data["note"],
            "tags": project_data["tags"],
            "iid": None,
            "fid": project_data["fid"],
            "reminders": {},
            "action": ActTyp.DRIPPING_WATER,
            "status": StatusEnum.ONGOING,
            "location": None,
            "sums": 0
        }
        pid = self._projects_db.add_plan(**plan_data)
        return pid

    def _projectdata2plandata(self, project_data: ProjectData):
        reminders: dict[int, ReminderDataDict] = {}
        if project_data["eid"] > 0:
            assert project_data["reminder"] is not None
            reminders[project_data["eid"]] = project_data["reminder"]     

        plan_data: PlanDataDict= {
            "name": project_data["name"],
            "note": project_data["note"],
            "tags": project_data["tags"],
            "iid": None,
            "fid": project_data["fid"],
            "reminders": reminders,
            "action": ActTyp.NOACTION,
            "status": project_data["status"],
            "location": None,
            "sums": 0
        }

        return plan_data

    @on_message("ModifyProject")
    def on_modify_project(self, **kwargs: object):
        project = cast(Project, kwargs["project"])
        pid = project["pid"]
        project_data = project["data"]

        # cast(ProjectPage, self._pages["Projects"]).items[pid].name = project_data["name"]

        return self._projects_db.modify_plan(pid, name=project_data["name"])

    def _plandata2projectdata(self, plan_data: PlanDataDict):
        reminder = None
        reminders = plan_data["reminders"]
        eid = -1
        if len(reminders) > 0:
            eid = next(iter(reminders.keys()))
            reminder = reminders[eid]
        project_data: ProjectData = {
            "name": plan_data['name'],
            "note": plan_data['note'],
            "tags": plan_data['tags'],
            "fid": plan_data['fid'],
            "status": plan_data["status"],
            "eid": eid,
            "reminder": reminder,
            "reminder_str": "",
            "is_expired": False,
            "next_reminder": None
        }
        return project_data

    @on_message("GetProjectDetail")
    def on_get_project_detail(self, **kwargs: object):
        pid = cast(int, kwargs["pid"])
        plan_data = self._projects_db.get_plandata(pid)
        project_data = self._plandata2projectdata(plan_data)

        return project_data

    @on_message("GetFatherProject")
    def on_get_father(self, **kwargs: object):
        pid = cast(int, kwargs["pid"])
        plan_data = self._projects_db.get_plandata(pid)
        fid = plan_data["fid"]
        if fid != -1:
            plan_data = self._projects_db.get_plandata(fid)
            father_data = self._plandata2projectdata(plan_data)
        else:
            father_data = default_project_data()
            father_data["name"] = "Projects"

        father_project: Project = {
            "pid": fid,
            "data": father_data
        }
        return father_project

    @on_message("GetChildrenProject")
    def on_get_children(self, **kwargs: object):
        pid = cast(int, kwargs["pid"])
        child_projects_data: dict[int, ProjectData] = {}
        if pid != -1 :
            children = self._projects_db.get_children(pid)
            for cid, plan in children.items():
                child_projects_data[cid] = self._plandata2projectdata(plan.data)
        else:
            children = self._projects_db.read_top_plans()
            for cid, plan_data in children.items():
                child_projects_data[cid] = self._plandata2projectdata(plan_data)
        return child_projects_data

    @on_message("GetNextReminderDtime")
    def _on_get_next_remider_dtime(self, **kwargs: object):
        eid = cast(int, kwargs["eid"])
        return self._schedule.next_reminder(eid)

    @on_message("CompleteProject")
    def on_complete_project(self, **kwargs: object):
        pid = cast(int, kwargs["pid"])
        completed = cast(bool, kwargs["completed"])
        status = StatusEnum.COMPLETED if completed else StatusEnum.ONGOING
        return self._projects_db.modify_plan(pid, status=status)

    @on_message("OpenEditProjectDlg")
    def on_open_edit_project_dialog(self, **kwargs: object):
        owner = cast(WinBasic, kwargs.pop("owner"))
        x, y = cast(tuple[int, int], kwargs['mousepos'])
        edit_project_dialog = EditProjectDialog(self, self._editdlg_cfg, owner)
        edit_project_dialog.do_show(owner, (x, y), **kwargs)

        return True

    @override
    def destroy(self, **kwargs: object):
        """ _summary_
        """
        for page in self._pages.values():
            page.destroy(**kwargs)
        self._pages.clear()
        super().destroy(**kwargs)
