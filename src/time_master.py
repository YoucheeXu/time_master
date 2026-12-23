#!/usr/bin/python3
# -*- coding: UTF-8 -*-
import json
import os
import tkinter.filedialog as tkFileDialog
from threading import Thread
from typing import cast, override

from pygui_simple.tkwin.tkcontrols import (
    MenuCtrl,  # pyright: ignore[reportUnusedImport]  # noqa: F401
    NotebookCtrl,  # pyright: ignore[reportUnusedImport]  # noqa: F401
    ScrollableFrameCtrl,  # pyright: ignore[reportUnusedImport]  # noqa: F401
    StyleCtrl,  # pyright: ignore[reportUnusedImport]  # noqa: F401
)
from pygui_simple.tkwin.tkwin import tkWin
from pygui_simple.winbasic import Container, on_message

from src.hour.hour_tab import HourTab
from src.project.project_tab import ProjectTab
from src.schedule import Schedule
from src.todo.todo_tab import TodoTab


class TimeMasterApp(Container):
    """ _summary_

    Attributes:
        _gui (_type_): _description_
        _schedule (_type_): _description_
        _tabhour (_type_): _description_
    """
    def __init__(self, curpath: str, xmlfile: str):
        """ _summary_

        Args:
            curpath (str): _description_
            xmlfile (str): _description_
        """
        super().__init__()
        self._app_path: str = curpath

        self._gui: tkWin = tkWin(self._app_path, xmlfile)
        self._gui.filter_message(self.process_message)

        bell_path = os.path.join(self._app_path, "resources", "bell.mp3")
        wather_mp3 = os.path.join(self._app_path, "resources", "water-drop-close-sonorous.mp3")
        self._schedule: Schedule = Schedule(bell_path, wather_mp3)

        self._tab_hour: HourTab = HourTab(self._gui, self._schedule)
        self._tab_todo: TodoTab = TodoTab(self._gui, self._schedule)
        self._tab_project: ProjectTab = ProjectTab(self._gui, self._schedule)

        self._schedule.register_tick_handler(self._tab_todo.tick)

    def open_user(self, usr_path: str):
        """ _summary_

        Args:
            usrpath (str): _description_
        """
        hours_db_path = os.path.join(usr_path, "hours.db")
        if not os.path.isfile(hours_db_path):
            self._tab_hour.new_hours(hours_db_path)
        else:
            self._tab_hour.open_hours(hours_db_path)

        todo_db_path = os.path.join(usr_path, "todos.db")
        if not os.path.isfile(todo_db_path):
            self._tab_todo.new_todos(todo_db_path)
        else:
            self._tab_todo.open_todos(todo_db_path)

        projects_db_path = os.path.join(usr_path, "projects.db")
        if not os.path.isfile(projects_db_path):
            self._tab_project.new_projects(projects_db_path)
        else:
            self._tab_project.open_projects(projects_db_path)

        self._schedule.event_to_agenda()

    def open(self, cfg_file: str):
        """ _summary_

        Args:
            cfg_file (str): _description_
        """
        with open(cfg_file, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            last_user = cast(str, cfg["LastUser"])
            for usr_cfg in cfg["Users"]:
                if usr_cfg["Name"] == last_user:
                    user_path = os.path.join(self._app_path, cast(str, usr_cfg["Data"]))
                    self.open_user(user_path)
                    break

    @on_message("NewUser")
    def on_new_user(self, **_: object):
        usrpath = tkFileDialog.askdirectory(
            title="Create user path",
            initialdir=os.path.join(self._app_path, "data")
        )
        if usrpath:
            self.open_user(usrpath)        

        return True

    @on_message("OpenUser")
    def on_open_user(self, **_: object):
        usrpath = tkFileDialog.askdirectory(
            title="Select user path",
            initialdir=os.path.join(self._app_path, "data")
        )
        if usrpath:
            self.open_user(usrpath)

        return True

    def run(self):
        """ _summary_
        """
        # asyncio.run(self._schedule.exec_schedule())
        # self._gui.go()
        r1 = Thread(target=self._schedule.exec)
        # r2 = Thread(target=self._gui.go)
        r1.daemon = True
        r1.start()
        # r1.join(0.1)
        # r2.start()
        # r1.join()
        # r2.join()
        self._gui.go()

    @override
    def destroy(self, **kwargs: object):
        """ _summary_
        """
        self._tab_hour.destroy(**kwargs)
        self._tab_todo.destroy(**kwargs)
        self._tab_project.destroy(**kwargs)
        print("App exit!")
