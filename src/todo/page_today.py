import datetime
import tkinter as tk
from tkinter import messagebox
from typing import TypedDict, Unpack, cast, override

from pygui_simple.winbasic import Widget, WinBasic, on_message
from pyutilities_simple.logit import pe, po, pv  # pyright: ignore[reportUnusedImport]  # noqa: F401

from src.database.time_database_type import (
    DayType,
    Reminder,
    ReminderDataDict,
    StatusEnum,
    TimeUnit,
    default_plan_data,
)
from src.todo.page_base import BaseTodoPage
from src.todo.todo_type import (
    COLORS,
    FONT_CONFIG,
    SWIPE_CONFIG,
    Todo,
    TodoData,
    TodoDataAttr,
    TodoOptionalData,
)


class TimeGroup(TypedDict):
    start: datetime.time
    end: datetime.time

TIME_GROUPS: dict[str, TimeGroup] = {
    "Morning": {"start": datetime.time(6, 0), "end": datetime.time(12, 0)},
    "Afternoon": {"start": datetime.time(12, 0), "end": datetime.time(18, 0)},
    "Evening": {"start": datetime.time(18, 0), "end": datetime.time(6, 0)},
    # "no_reminder": {"start": None, "end": None}
}


# FIXME: Drag-and-drop sorting is not working properly. 
class TodayTodoPage(BaseTodoPage):
    def __init__(self, parent: Widget, owner: WinBasic, title: str):
        super().__init__(parent, owner, title)

        self._editing_todo_id: int | None = None

        self._placeholder_text: str = "Add new todo..."

        self._original_todo_id: int | None = None
        self._current_offset_y: int = 0
        self._drag_placeholder: tk.Frame | None = None

        self._wrapper: tk.Frame # TODO

        # setup_add_todo
        add_frame = tk.Frame(self._content_frame.control, bg=COLORS["background"], height=60)
        add_frame.pack(fill="x", padx=15, pady=10)

        # Input field
        self._todo_entry: tk.Entry = tk.Entry(
            add_frame, font=FONT_CONFIG["body"], bg=COLORS["card"], fg=COLORS["primary_text"],
            insertbackground=COLORS["accent"], relief="flat", bd=0, highlightthickness=0
        )
        self._todo_entry.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self._setup_entry_placeholder(self._todo_entry, self._placeholder_text)
        _ = self._todo_entry.bind("<Return>", self._on_add_todo)

        # Add button
        add_btn = tk.Button(
            add_frame, text="Add", font=FONT_CONFIG["small"],
            bg=COLORS["accent"], fg="white", borderwidth=0, relief="flat",
            command=self._on_add_todo, width=8
        )
        add_btn.pack(side="right", padx=5, pady=5)

        self._group_order.append("No reminder")
        for group_name in TIME_GROUPS:
            self._group_order.append(group_name)

    def on_window_resize(self, _: tk.Event) -> None:
        # if event.widget == self._parent:
        # if event.widget == self._gui.win:
            # self.render_todo_list()
        pass

    @override
    def get_todo_group(self, todo_data: TodoData):
        next_reminder_dtime = todo_data["next_reminder_dtime"]
        if next_reminder_dtime:
            reminder_time = next_reminder_dtime.time()
            if TIME_GROUPS["Morning"]["start"] <= reminder_time < TIME_GROUPS["Morning"]["end"]:
                return "Morning"
            elif TIME_GROUPS["Afternoon"]["start"] <= reminder_time < TIME_GROUPS["Afternoon"]["end"]:
                return "Afternoon"
            else:
                return "Evening"
        return "No reminder"

    def get_stats_text(self) -> str:
        total = len(self._todos_data)
        completed = sum(1 for todo in self._todos_data.values() if todo["status"] == StatusEnum.COMPLETED)

        return f"Completed {completed} / Total {total}"

    def _on_add_todo(self, _0: tk.Event | None = None) -> None:
        if not self._todo_entry:
            return

        text = self._todo_entry.get().strip()
        if text == self._placeholder_text or not text:
            _ = messagebox.showwarning("Warning", "Please enter todo content!")
            return

        # Create new todo
        plan_data = default_plan_data()
        plan_data['name'] = text

        new_todo: TodoData = {
            "name": plan_data["name"],
            "note": plan_data["note"],
            "tags": plan_data["tags"],
            "fid": plan_data["fid"],
            "status": plan_data["status"],
            "reminder": None,
            "next_reminder_dtime": None
        }

        tid = cast(int, self.owner.process_message("NewTodo",
            tododata=new_todo, plandata=plan_data))

        self._todos_data[tid] = new_todo

        self.render_todo_list()
        # self.update_stats()

        # Reset input
        self._todo_entry.delete(0, tk.END)
        self._todo_entry.insert(0, self._placeholder_text)
        _ = self._todo_entry.config(fg=COLORS["placeholder"])

    def delete_todo_by_id(self, todo_id: int) -> None:
        # Remove from list
        del self._todos_data[todo_id]

        # Save and refresh
        _ = self.owner.process_message("DeleteTodo", tid=todo_id)
        self.render_todo_list()
        # self.update_stats()

    # TODO:
    @override
    def tick(self) -> None:
        now = datetime.datetime.now()
        for tid, tudu_item in self._todo_items.items():
            tudu_item_data = tudu_item.data
            old_is_expired = tudu_item_data["is_expired"]
            if next_reminder_dtime := self._todos_data[tid]["next_reminder_dtime"]:
                tudu_item_data["is_expired"] = next_reminder_dtime < now
                if old_is_expired != tudu_item_data["is_expired"]:
                    self._todo_items[tid].update_text_display(is_expired=True)

    @override
    def _on_global_click(self, **kwargs: object):
        self._todo_entry.delete(0, tk.END)
        self._todo_entry.insert(0, self._placeholder_text)
        _ = self._todo_entry.config(fg=COLORS["placeholder"])

        self._content_frame.control.focus()

        if not self._editing_todo_id:
            return True

        # Check if click is outside edit field
        # widget = event.widget
        # if widget == self._current_edit_entry or widget in self._current_edit_entry.winfo_children():
        #     return

        self._todo_items[self._editing_todo_id].save_edit()

        return super()._on_global_click()

    # def update_stats(self) -> None:
    #     if self._stats_label:
    #         _ = self._stats_label.config(text=self.get_stats_text())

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

    def _create_drag_placeholder(self, reference_item: tk.Frame) -> None:
        if self._drag_placeholder:
            self._drag_placeholder.destroy()

        # tudu_items: list[tk.Frame] = [w for w in self._todo_container.winfo_children() if hasattr(w, "todo_id")]
        tudu_items = [w for w in self._todos_container.winfo_children() if hasattr(w, "todo_id")]
        ref_index: int = tudu_items.index(reference_item) if reference_item in tudu_items else 0

        self._drag_placeholder = tk.Frame(
            self._todos_container, bg=COLORS["drag_placeholder"],
            height=SWIPE_CONFIG["placeholder_height"], width=400
        )
        if ref_index < len(tudu_items):
            self._drag_placeholder.pack(fill="x", pady=0, before=tudu_items[ref_index])

    def _move_drag_placeholder(self, target_index: int) -> None:
        if not self._drag_placeholder:
            return

        # tudu_items: list[tk.Frame] = [w for w in self._todo_container.winfo_children() if hasattr(w, "todo_id")]
        tudu_items = [w for w in self._todos_container.winfo_children() if hasattr(w, "todo_id")]
        if 0 <= target_index < len(tudu_items):
            self._drag_placeholder.pack_forget()
            self._drag_placeholder.pack(fill="x", pady=0, before=tudu_items[target_index])

    def _handle_drag_sort(self, dy: int) -> None:
        self._current_offset_y = dy
        self._wrapper.place(y=self._wrapper.winfo_y() + dy)

        # Find nearest todo item
        # tudu_items: list[tk.Frame] = [w for w in self._todo_container.winfo_children() if hasattr(w, "todo_id")]
        tudu_items = [w for w in self._todos_container.winfo_children() if hasattr(w, "todo_id")]
        current_y: int = self._wrapper.winfo_y() + SWIPE_CONFIG["placeholder_height"] // 2

        nearest_index: int = -1
        min_distance: float = float("inf")

        for idx, item in enumerate(tudu_items):
            if item == self._wrapper:
                continue
            item_y: int = item.winfo_y() + SWIPE_CONFIG["placeholder_height"] // 2
            distance: float = abs(item_y - current_y)

            if distance < min_distance:
                min_distance = distance
                nearest_index = idx

        if nearest_index != -1 and nearest_index != self._last_nearest_index:
            self._move_drag_placeholder(nearest_index)
            self._last_nearest_index: int = nearest_index

    def _finalize_drag_sort(self) -> None:
        """ Complete drag sorting and update todo order"""
        if not self._drag_placeholder or not self._original_todo_id:
            return

        # Get current order of todo items
        # tudu_items: list[tk.Frame] = [w for w in self._todo_container.winfo_children() if hasattr(w, "todo_id")]
        tudu_items = [w for w in self._todos_container.winfo_children() if hasattr(w, "todo_id")]
        placeholder_index: int = tudu_items.index(self._drag_placeholder) if self._drag_placeholder in tudu_items else -1

        if placeholder_index == -1:
            return

        # Find original todo
        # original_todo = next((t for t in self._todos_data if t["iid"] == self._original_todo_id), None)
        # if not original_todo:
        #     return

        # Remove original todo from list
        # self._todos_data = [t for t in self._todos_data if t["iid"] != self._original_todo_id]

        # Insert at new position
        # self._todos_data.insert(placeholder_index, original_todo)

        # Save and re-render
        # self.save_todos()
        self.render_todo_list()

    @on_message("ModifyTodo")   # come from TodoItem or EditTodoDialog
    def on_modify_todo(self, tid: int, **kwargs: Unpack[TodoOptionalData]):
        tudu_data = self._todos_data[tid]
        for attr in TodoDataAttr:
            if attr in kwargs:
                new_val = \
                    cast(str | list[str] | int | Reminder | datetime.datetime | None, kwargs[attr])
                match attr:
                    case "note":
                        new_note = cast(str, new_val)
                        tudu_data["note"] = new_note
                        self._todo_items[tid].update_text_display(note=new_note)
                    case "name" | "tags" | "fid":
                        tudu_data[attr] = new_val  # pyright: ignore[reportGeneralTypeIssues]
                    case "reminder":
                        new_reminder = cast(Reminder | None, new_val)
                        old_reminder = tudu_data["reminder"]
                        tudu_data["reminder"] = new_reminder
                        if new_reminder:
                            eid = new_reminder["eid"]
                            old_eid = old_reminder["eid"] if old_reminder else 0
                            if eid:
                                if old_eid:
                                    assert eid == old_eid
                                    _ = self.owner.process_message("ModifyTodoReminder",
                                        tid=tid, eid=eid, reminder_data=new_reminder["data"])
                                else:
                                    _ = self.owner.process_message("AddTodoReminder",
                                        tid=tid, eid=eid, reminder_data=new_reminder["data"])

                                next_reminder_dtime = cast(datetime.datetime | None,
                                    self.owner.process_message("GetNextReminderDtime", eid=eid))
                                if next_reminder_dtime:
                                    now = datetime.datetime.now()
                                    today = now.date()
                                    if next_reminder_dtime.date() == today:
                                        reminder_str = \
                                            self._get_reminder_str(new_reminder["data"])
                                        is_expired = next_reminder_dtime < now
                                        self._todo_items[tid].update_text_display(reminder_str = reminder_str,
                                            is_expired=is_expired)
                                    else:
                                        del self._todos_data[tid]
                            else:
                                if old_eid:
                                    _ = self.owner.process_message("DelTodoReminder",
                                        tid=tid, eid=eid)
                                tudu_data["reminder"] = None

                            self.render_todo_list()
                    case _:
                        raise KeyError(f"There is no {attr} in #{tid} todo {tudu_data['name']}")

        return self.owner.process_message("ModifyTodo", tid=tid, **kwargs)

    @on_message("DeleteTodo")
    def on_delete_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        self.delete_todo_by_id(tid)

        return True

    @on_message("CompleteTodo")
    def on_complete_todo(self, **kwargs: object):
        tid = cast(int, kwargs["tid"])
        tudu_data = self._todos_data[tid]
        reminder = tudu_data["reminder"]
        now = datetime.datetime.now()
        today = now.date()

        # Next reminder
        if reminder:
            eid = reminder["eid"]
            next_reminder_dtime = cast(datetime.datetime | None,
                self.owner.process_message("GetNextReminderDtime",
                    eid=eid, from_dtime=tudu_data["next_reminder_dtime"]))
        else:
            next_reminder_dtime = None

        # Mark complete, update item
        if not next_reminder_dtime:
            tudu_data["status"] = StatusEnum.COMPLETED
            del self._todo_items[tid]
        else:
            assert reminder is not None
            reminder_str = self._get_reminder_str(reminder["data"])
            is_expired = next_reminder_dtime < now
            self._todo_items[tid].update_text_display(reminder_str=reminder_str, is_expired=is_expired)

        # Notify owner
        _ = self.owner.process_message("RecordTodo", tid=tid,
            strt_dtime=now, status=tudu_data["status"])

        # update self
        if not next_reminder_dtime:
            del self._todos_data[tid]
        else:
            if next_reminder_dtime.date() != today:
                del self._todos_data[tid]
            else:
                self._todos_data[tid] = tudu_data
        self.render_todo_list()

        return True
