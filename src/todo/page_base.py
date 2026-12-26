import datetime
import tkinter as tk
from abc import ABCMeta, abstractmethod
from typing import cast, override

from pygui_simple.winbasic import Widget, WinBasic

from src.database.time_database_type import (
    ReminderDataDict,
    StatusEnum,
    reminder2str,
    time2str,
)
from src.pagectrl import PageCtrl
from src.todo.todo_item import TodoItem
from src.todo.todo_type import COLORS, FONT_CONFIG, Todo, TodoData, TodoItemData


class BaseTodoPage(PageCtrl, metaclass=ABCMeta):
    """ Base class for all Todo pages (shared UI structure).

    This class provides a reusable UI template for all four todo pages, including
    a title bar with a back button to TodoTab and a content frame for page-specific
    widgets. All concrete pages inherit from this class.

    Args:
        parent: Parent widget (root window or container frame)
        controller: Main application instance for frame navigation
        page_title: Display title for the page's title bar
    """
    def __init__(self, parent: Widget, owner: WinBasic,
            title: str, width: int = 390, **kwargs: object):
        super().__init__(parent, title, owner, width=width, **kwargs)

        self._width: int = width

        self._todos_container: tk.Frame = self._scrollable_frame.control

        self._todos_data: dict[int, TodoData] = {}
        self._todo_items: dict[int, TodoItem] = {}

        self._group_order: list[str] = []

    @override
    def _go_back(self, event: tk.Event) -> None:
        """ Navigate back to the main TodoTab frame.

        Triggers the main app's frame switching method to display TodoTab.
        """
        _ = self.owner.process_message("ShowMainPage")

    @abstractmethod
    def get_todo_group(self, todo_data: TodoData) -> str:
        pass

    def group_todos(self):
        grouped_todos: dict[str, list[Todo]] = {}

        # Sort by creation time (newest first)
        # sorted_todos = sorted(self._todos, key=lambda x: x["created_at"], reverse=True)
        sorted_todos = self._todos_data

        for tid, todo_data in sorted_todos.items():
            group_key = self.get_todo_group(todo_data)

            tudu: Todo = {
                "tid": tid,
                "data": todo_data,
            }
            if group_key not in grouped_todos:
                grouped_todos[group_key] = []
            grouped_todos[group_key].append(tudu)

        return grouped_todos

    def _get_reminder_str(self, reminder_data: ReminderDataDict | None):
        if reminder_data:
            reminder_time = reminder_data["clk_time"]
            clock_str= time2str(reminder_time)
            cyc_str, _ = reminder2str(reminder_data)
            reminder_str = f"Remind: {clock_str} 🔁 {cyc_str[:-5]} "
        else:
            reminder_str = "No reminder"
        return reminder_str

    def render_todo_list(self) -> None:
        # Clear existing items
        for widget in self._todos_container.winfo_children():
            widget.destroy()
        self._todo_items.clear()

        # Group todos
        grouped_todos = self.group_todos()

        # Check if empty
        has_any_todo = any(len(v) > 0 for v in grouped_todos.values())
        if not has_any_todo:
            empty_label = tk.Label(
                self._todos_container, text="No todos yet! Add one below.",
                font=FONT_CONFIG["body"], bg=COLORS["background"], fg=COLORS["secondary_text"]
            )
            empty_label.pack(pady=50)
            return

        # Render groups
        for group_key, tudus_in_group in grouped_todos.items():

            # Group title
            _ = self.create_group_title(group_key)

            now = datetime.datetime.now()
            for idx, todo in enumerate(tudus_in_group):
                show_divider = (idx < len(tudus_in_group) - 1)
                tudu_data = todo["data"]
                next_reminder_dtime = tudu_data["next_reminder_dtime"]
                reminder_str = "No reminder"
                if reminder := tudu_data["reminder"]:
                    reminder_data = reminder["data"]
                    if reminder["eid"]:
                        reminder_str = self._get_reminder_str(reminder_data)
                tudu_item_data: TodoItemData = {
                    "name": tudu_data["name"],
                    "note": tudu_data["note"],
                    "reminder_str": reminder_str,
                    "is_expired": False if not next_reminder_dtime else next_reminder_dtime < now,
                    "is_completed": tudu_data['status'] == StatusEnum.COMPLETED,
                }
                tudu_item = TodoItem(self._todos_container,
                    todo["tid"], tudu_item_data, self, width=self._width, show_divider=show_divider)
                self._todo_items[todo["tid"]] = tudu_item

        # Update scroll region
        self._todos_container.update_idletasks()

    def create_group_title(self, title: str) -> tk.Frame:
        title_frame = tk.Frame(self._todos_container, bg=COLORS["background"], height=30, width=400)
        title_frame.pack(fill="x", padx=20, pady=(15, 5))

        tk.Label(
            title_frame, text=title, font=FONT_CONFIG["group_title"],
            bg=COLORS["background"], fg=COLORS["group_title"]
        ).pack(anchor="w", padx=5)

        return title_frame

    @override
    def refresh(self, **kwargs: object):
        if "todos" in kwargs:
            self._todos_data = cast(dict[int, TodoData], kwargs["todos"])
        self.render_todo_list()
        # self.update_stats()

    def tick(self):
        pass
