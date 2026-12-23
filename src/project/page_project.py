import tkinter as tk
from datetime import datetime
from tkinter import messagebox
from typing import cast, override

from pygui_simple.winbasic import Widget, WinBasic, on_message
from pyutilities_simple.logit import pe, po, pv  # pyright: ignore[reportUnusedImport]  # noqa: F401

from src.database.time_database_type import (
    ReminderDataDict,
    StatusEnum,
    reminder2str,
    time2str,
)
from src.pagectrl import PageCtrl
from src.project.project_item import ProjectItem
from src.project.project_type import (
    COLORS,
    FONT_CONFIG,
    Project,
    ProjectData,
    default_project_data,
)


class ProjectPage(PageCtrl):
    def __init__(self, parent: Widget, owner: WinBasic, title: str) -> None:
        self._width: int = 390
        super().__init__(parent, title, owner, width=self._width)

        self._pid: int = -1
        self._project_data: ProjectData = default_project_data()

        self._ongoing_projects_data: dict[int, ProjectData] = {}
        self._ongoing_project_items: dict[int, ProjectItem] = {}

        self._completed_projects_data: dict[int, ProjectData] = {}
        self._completed_project_items: dict[int, ProjectItem] = {}

        self._placeholder_text: str = "Add new project..."

        self._projects_container: tk.Frame = self._scrollable_frame.control

        self._ongoing_projects_frame: tk.Frame = tk.Frame(self._projects_container, bg=COLORS["background"], width=350)
        self._ongoing_projects_frame.pack(fill="x", padx=5, pady=5)

        completed_container_frame: tk.Frame = tk.Frame(self._projects_container, bg=COLORS["background"], width=380)
        completed_container_frame.pack(fill="x", padx=5, pady=5)

        self._completed_label: tk.Label = tk.Label(
            completed_container_frame, text="> Finshed", font=FONT_CONFIG["group_title"],
            bg=COLORS["background"], fg=COLORS["group_title"]
        )
        self._completed_label.pack(anchor="w", padx=0)
        _ = self._completed_label.bind("<Button-1>", self._toggle_finished)

        self._completed_projects_frame: tk.Frame = tk.Frame(completed_container_frame, bg=COLORS["background"], width=350)
        self._completed_projects_frame.pack(fill="x", padx=(20,0), pady=5)

        # setup_add_todo
        add_frame = tk.Frame(cast(tk.Widget, self._content_frame.control),
            bg=COLORS["background"], height=60)
        add_frame.pack(fill="x", padx=15, pady=10)

        # Input field
        self._project_entry: tk.Entry = tk.Entry(
            add_frame, font=FONT_CONFIG["body"], bg=COLORS["card"], fg=COLORS["primary_text"],
            insertbackground=COLORS["accent"], relief="flat", bd=0, highlightthickness=0
        )
        self._project_entry.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self._setup_entry_placeholder(self._project_entry, self._placeholder_text)
        _ = self._project_entry.bind("<Return>", self._on_add_project)

        # Add button
        add_btn = tk.Button(
            add_frame, text="Add", font=FONT_CONFIG["small"],
            bg=COLORS["accent"], fg="white", borderwidth=0, relief="flat",
            command=self._on_add_project, width=8
        )
        add_btn.pack(side="right", padx=5, pady=5)

        self._show_finished: bool = False

    @property
    def items(self):
        return self._ongoing_project_items

    def _get_reminder_str(self, reminder_data: ReminderDataDict | None):
        if reminder_data:
            reminder_time = reminder_data["clk_time"]
            clock_str= time2str(reminder_time)
            cyc_str, _ = reminder2str(reminder_data)
            reminder_str = f"Remind: {clock_str} 🔁 {cyc_str[:-5]} "
        else:
            reminder_str = "No reminder"
        return reminder_str

    def _projectdata2project(self, pid: int, project_data: ProjectData):
        project_data["reminder_str"] = self._get_reminder_str(project_data["reminder"])
        project_data["next_reminder"] = cast(datetime | None,
            self.owner.process_message("GetNextReminderDtime", eid=project_data["eid"]))
        project_data["is_expired"] = project_data["next_reminder"] < datetime.now() if project_data["next_reminder"] else False

        project: Project = {
            "pid": pid,
            "data": project_data
        }
        return project

    def _render_projects_list(self) -> None:
        if not self._projects_container:
            return

        # # Clear existing items
        # for widget in self._projects_container.winfo_children():
        #     widget.destroy()

        # self._ongoing_projects_frame: tk.Frame = tk.Frame(self._projects_container, bg=COLORS["background"], width=350)
        # self._ongoing_projects_frame.pack(fill="x", padx=5, pady=5)

        for project_item in self._ongoing_project_items.values():
            project_item.destroy()
        self._ongoing_project_items.clear()
        _ = self._ongoing_projects_frame.configure(height=0)
        self._ongoing_projects_frame.update_idletasks()

        for pid, project_data in self._ongoing_projects_data.items():
            project = self._projectdata2project(pid, project_data)
            show_divider = False
            project_item = ProjectItem(self._ongoing_projects_frame,
                project, self, width=self._width-10, show_divider=show_divider)
            self._ongoing_project_items[pid] = project_item
            project_item.pack(fill="x", pady=0)

        # completed_container_frame: tk.Frame = tk.Frame(self._projects_container, bg=COLORS["background"], width=380)
        # completed_container_frame.pack(fill="x", padx=5, pady=5)

        # self._completed_label: tk.Label = tk.Label(
        #     completed_container_frame, text="> Finshed", font=FONT_CONFIG["group_title"],
        #     bg=COLORS["background"], fg=COLORS["group_title"]
        # )
        # self._completed_label.pack(anchor="w", padx=0)
        # _ = self._completed_label.bind("<Button-1>", self._toggle_finished)

        # self._completed_projects_frame: tk.Frame = tk.Frame(completed_container_frame, bg=COLORS["background"], width=350)
        # self._completed_projects_frame.pack(fill="x", padx=(20,0), pady=5)

        for project_item in self._completed_project_items.values():
            project_item.destroy()
        self._completed_project_items.clear()
        _ = self._completed_projects_frame.configure(height=0)
        self._completed_projects_frame.update_idletasks()

        for pid, project_data in self._completed_projects_data.items():
            completed_project = self._projectdata2project(pid, project_data)
            completed_project_item = ProjectItem(self._completed_projects_frame,
                    completed_project, self, width=350, completed=True, show_divider=False)
            self._completed_project_items[pid] = completed_project_item
            completed_project_item.pack(fill="x", padx=(0,0), pady=0)
            self._completed_projects_frame.pack_forget()

        # Update scroll region
        self._projects_container.update_idletasks()

    def _toggle_finished(self, _0: tk.Event):
        self._show_finished = not self._show_finished
        if self._show_finished:
            self._completed_projects_frame.pack(fill="x", padx=(20,0), pady=5)
            _ = self._completed_label.config(text="⌄ Finshed")
        else:
            self._completed_projects_frame.pack_forget()
            _ = self._completed_label.config(text="> Finshed")

    @override
    def refresh(self, **kwargs: object):
        if "projects" in kwargs:
            self._ongoing_projects_data = cast(dict[int, ProjectData], kwargs["projects"])
        if "completed_projects" in kwargs:
            self._completed_projects_data = cast(dict[int, ProjectData], kwargs["completed_projects"]) 

        self._render_projects_list()

    def _on_add_project(self, _0: tk.Event | None = None):
        if not self._project_entry:
            return

        text = self._project_entry.get().strip()
        if text == self._placeholder_text or not text:
            _ = messagebox.showwarning("Warning", "Please enter project content!")
            return

        # Create new project
        new_project: ProjectData = {
            "name": text,
            "note": "",
            "tags": [],
            "fid": self._pid,
            "status": StatusEnum.ONGOING,
            "eid": -1,
            "reminder": None,
            "reminder_str": "",
            "is_expired": False,
            "next_reminder": None
        }

        pid = cast(int, self.owner.process_message("NewProject",
            project_data=new_project))

        self._ongoing_projects_data[pid] = new_project

        self._render_projects_list()
        # self.update_stats()

        # Reset input
        self._project_entry.delete(0, tk.END)
        self._project_entry.insert(0, self._placeholder_text)
        _ = self._project_entry.config(fg=COLORS["placeholder"])

    @override
    def _go_back(self, event: tk.Event) -> None:
        """ Navigate back
        """
        if self._pid != -1:
            project = cast(Project, self.owner.process_message("GetFatherProject", pid=self._pid))
            self._project_data = project["data"]
            self._pid = project["pid"]

            self._read_children()

            self.title(self._project_data["name"])
            self._render_projects_list()

    def _setup_entry_placeholder(self, entry: tk.Entry, placeholder: str) -> None:
        def on_focus_in(_0: tk.Event) -> None:
            if entry.get() == placeholder:
                entry.delete(0, tk.END)
                _ = entry.config(fg=COLORS["primary_text"])

        def on_focus_out(_0: tk.Event) -> None:
            if not entry.get().strip():
                entry.insert(0, placeholder)
                _ = entry.config(fg=COLORS["placeholder"])

        # Initialize placeholder
        entry.insert(0, placeholder)
        _ = entry.config(fg=COLORS["placeholder"])
        _ = entry.bind("<FocusIn>", on_focus_in)
        _ = entry.bind("<FocusOut>", on_focus_out)

    def _read_children(self):
        self._ongoing_projects_data.clear()
        self._completed_projects_data.clear()
        if child_projects_data := cast(dict[int, ProjectData] | None,
            self.owner.process_message("GetChildrenProject", pid=self._pid)):
            for pid, projectdata in child_projects_data.items():
                status = projectdata["status"]
                if status == StatusEnum.COMPLETED:
                    self._completed_projects_data[pid] = projectdata
                else:
                    self._ongoing_projects_data[pid] = projectdata

    @on_message("LookDetail")
    def on_look_detail(self, **kwargs: object):
        self._pid = cast(int, kwargs["pid"])

        self._project_data = cast(ProjectData,
            self.owner.process_message("GetProjectDetail", pid=self._pid))
        self._read_children()

        self.title(self._project_data["name"])
        self._render_projects_list()

        return True

    @on_message("ModifyProject")
    def on_modify_project(self, **kwargs: object):
        project = cast(Project, kwargs["project"])
        pid = project["pid"]
        project_data = project["data"]

        # self._ongoing_projects_data[pid] = project_data
        self._ongoing_project_items[pid].name = project_data["name"]

        return self.owner.process_message("ModifyProject", project=project)

    @on_message("CompleteProject")
    def on_complete_project(self, **kwargs: object):
        pid = cast(int, kwargs["pid"])
        completed = cast(bool, kwargs["completed"])

        if completed:
            self._completed_projects_data[pid] = self._ongoing_projects_data[pid]
            del self._ongoing_projects_data[pid]
        else:
            self._ongoing_projects_data[pid] = self._completed_projects_data[pid]
            del self._completed_projects_data[pid]

        self._render_projects_list()

        return self.owner.process_message("CompleteProject", pid=pid, completed=completed)
