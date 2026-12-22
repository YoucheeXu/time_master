import tkinter as tk
from typing import Any

from pygui_simple.winbasic import Container
from pyutilities_simple.logit import po, pv  # pyright: ignore[reportUnusedImport]  # noqa: F401

from src.project.project_type import (
    COLORS,
    FONT_CONFIG,
    SWIPE_CONFIG,
    Project,
)
from src.roundcheckbutton import RoundCheckbutton


class ProjectItem:
    def __init__(
        self, parent: tk.Frame, project: Project, owner: Container, *,
            width: int, completed: bool = False, show_divider: bool = True) -> None:
        self._parent: tk.Frame = parent
        self._owner: Container = owner
        self._completed: bool = completed
        self._show_divider: bool = show_divider

        self._project: Project = project

        self._reminder_str: str = ""
        self._expired: bool = False

        # Core UI containers
        self._wrapper: tk.Frame = tk.Frame(
            parent, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"], width=width
        )

        self._content_frame: tk.Frame = tk.Frame(
            self._wrapper, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"], width=width
        )
        self._content_frame.place(x=0, y=0, relwidth=1.0)
  
        # Create UI components
        self._create_left_area()
        self._create_right_buttons()
        self._create_divider()
        self._bind_events()

        self._expired = self._project["data"]["is_expired"]
        self._reminder_str = self._project["data"]["reminder_str"]
        self._update_display(self._reminder_str, self._expired, self._completed)

    @property
    def project(self):
        return self._project

    @project.setter
    def project(self, val: Project):
        self._project = val
        pv(self._project)

    @property
    def name(self):
        return self._project["data"]["name"]

    @name.setter
    def name(self, val: str):
        self._project["data"]["name"] = val
        _ = self._name_label.config(text=val)

    def pack(self, **kwargs: Any):
        self._wrapper.pack(**kwargs)

    def _create_left_area(self) -> None:
        self._left_area: tk.Frame = tk.Frame(
            self._content_frame, bg=COLORS["background"], height=SWIPE_CONFIG["placeholder_height"]
        )
        self._left_area.pack(side="left", fill="both", expand=True)
        _ = self._left_area.pack_propagate(False)

        self._checkbox: RoundCheckbutton = RoundCheckbutton(
            self._left_area, callback=self._on_toggle_completed
        )

        self._text_container: tk.Frame = tk.Frame(self._left_area, bg=COLORS["background"])
        self._text_container.pack(side="left", fill="both", expand=True)

    def _create_right_buttons(self) -> None:
        self._btn_container: tk.Frame = tk.Frame(
            self._content_frame, bg=COLORS["background"], width=80, height=SWIPE_CONFIG["placeholder_height"]
        )
        self._btn_container.pack(side="right", padx=5, pady=0, fill="y")
        _ = self._btn_container.pack_propagate(False)

        # More options button
        self._more_btn: tk.Button = tk.Button(
            self._btn_container, text="⋮", font=("Arial", 14, "bold"), bg=COLORS["background"],
            fg=COLORS["accent"], borderwidth=0, relief="flat", width=2, height=2)
        _ = self._more_btn.configure(command=lambda: self._on_open_detail(self._more_btn.winfo_rootx(),
            self._more_btn.winfo_rooty()))
        # self._more_btn.pack_forget()
        self._more_btn.pack(side="top", padx=2, pady=0)

        # Edit-mode delete button
        # self._delete_btn: tk.Button = tk.Button(
        #     self._btn_container, text="x", font=FONT_CONFIG["small"], bg=COLORS["background"],
        #     fg=COLORS["danger"], borderwidth=0, width=4)
        # _ = self._delete_btn.configure(command=self._on_delete_todo)
        # # self._delete_btn.pack_forget()
        # self._delete_btn.pack(side="bottom", padx=2, pady=0)

    def _create_divider(self) -> None:
        if self._show_divider:
            self._divider: tk.Frame = tk.Frame(
                self._wrapper, bg=COLORS["border"], height=1, width=360 - 30
            )
            self._divider.place(x=30, y=SWIPE_CONFIG["placeholder_height"]-1)

    def _bind_events(self) -> None:
        # Text edit event
        _ = self._text_container.bind("<Button-1>", self._on_text_click)

    def _on_text_click(self, _0: tk.Event):
        _ = self._owner.process_message("LookDetail", pid=self._project["pid"])

    def _update_display(self, reminder_str: str, is_expired: bool = False, is_completed: bool = False):
        self._checkbox.select(is_completed)

        # Clear text container
        for widget in self._text_container.winfo_children():
            widget.destroy()

        # Text styling
        text_color = COLORS["secondary_text"] \
            if is_completed else COLORS["primary_text"]
        strike: str = "overstrike" if is_completed else "normal"

        # Main text frame
        text_frame: tk.Frame = tk.Frame(self._text_container, bg=COLORS["background"])
        text_frame.pack(side="left", fill="both", expand=True, padx=5, pady=2)

        # title
        self._name_label: tk.Label = tk.Label(
            text_frame, text=self._project["data"]["name"],
            font=(FONT_CONFIG["body"][0], FONT_CONFIG["body"][1], "bold", strike),
            bg=COLORS["background"], fg=text_color, anchor="w", wraplength=280, justify="left"
        )
        self._name_label.pack(side="top", fill="x", anchor="w")

        # Note text
        note_label: tk.Label = tk.Label(
            text_frame, text=self._project["data"]["note"],
            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike),
            bg=COLORS["background"], fg=COLORS["secondary_text"], anchor="w", wraplength=280, justify="left"
        )
        if self._project.get("note", "").strip():
            note_label.pack(side="top", fill="x", anchor="w", pady=(0, 1))
        else:
            note_label.pack_forget()

        reminder_color: str = COLORS["danger"] if is_expired else COLORS["secondary_text"]

        reminder_label: tk.Label = tk.Label(
            text_frame, text=reminder_str,
            font=(FONT_CONFIG["small"][0], FONT_CONFIG["small"][1], strike),
            bg=COLORS["background"], fg=reminder_color, anchor="w", wraplength=280, justify="left"
        )
        reminder_label.pack(side="top", fill="x", anchor="w")

        # Bind edit events
        for widget in [text_frame, self._name_label, note_label, reminder_label]:
            _ = widget.bind("<Button-1>", self._on_text_click)
            _ = widget.bind("<B1-Motion>", lambda e: "break")

    def _on_toggle_completed(self) -> None:
        self._completed = not self._completed

        self._update_display(self._reminder_str, self._expired, self._completed)

        # Notify to owner
        _ = self._owner.process_message("CompleteProject", pid=self._project["pid"], completed=self._completed)

    # def _on_delete_todo(self):
    #     if not messagebox.askyesno("Confirmation", "Are you sure to delete this todo?"):
    #         return

    #     _ = self._owner.process_message("DeleteTodo", pid=self._project["pid"])

    def _on_open_detail(self, x: int, y: int) -> None:
        _ = self._owner.process_message("OpenEditProjectDlg", mousepos=[x,y], project=self._project, owner=self._owner)
        # pv(self._todo_dict)

    # TODO
    def tick(self) -> None:
        # calc status
        pass
        # self._checkbox.set_checked(updated_data["status"] == StatusEnum.COMPLETED)
        # self._update_text_display()

    def destroy(self):
        for widget in self._wrapper.winfo_children():
            widget.destroy()
        self._wrapper.destroy()
